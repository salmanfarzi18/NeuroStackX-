import os
from pathlib import Path
import pandas as pd
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.config import settings
from app.models.models import Expense, GeneratedReport, Product, ExecutiveDecision, Inventory, InventoryRecommendation, Sale
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

class ReportingEngine:
    def __init__(self, db: Session):
        self.db = db
        self.reports_dir = str((settings.DATA_DIR or Path(__file__).resolve().parents[2]) / "reports")
        os.makedirs(self.reports_dir, exist_ok=True)

    def stock_totals(self):
        return dict(self.db.query(Inventory.product_id, func.sum(Inventory.quantity_on_hand))
                    .group_by(Inventory.product_id).all())

    def generate_executive_summary_json(self) -> dict:
        """
        Compiles an executive summary structure of warehouse status.
        """
        products = self.db.query(Product).all()
        decisions = self.db.query(ExecutiveDecision).all()
        
        stock = self.stock_totals()
        total_value = sum(stock.get(p.id, 0) * p.price for p in products)
        stockout_risk_count = sum(1 for p in products if stock.get(p.id, 0) <= 15)
        pending_reorders = sum(1 for d in decisions if d.decision_type == "procure" and d.status == "Pending")
        approved_reorders = sum(1 for d in decisions if d.decision_type == "procure" and d.status == "Approved")
        
        return {
            "summary_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "total_products": len(products),
            "total_inventory_value": round(total_value, 2),
            "stockout_risk_items": stockout_risk_count,
            "pending_reorders": pending_reorders,
            "approved_reorders": approved_reorders,
            "forecast_accuracy": None,
            "overall_status": "Healthy" if stockout_risk_count < 3 else "Attention Required"
        }

    def generate_report_file(
        self, report_type: str, file_format: str, generated_by: str = "System",
        *, start_date: date | None = None, end_date: date | None = None,
    ) -> GeneratedReport:
        """
        Generates a file report (CSV, EXCEL, or PDF) for the warehouse state,
        stores the file in the reports directory, and records metadata in the database.
        """
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        report_name = f"{report_type}_Report_{timestamp}_{uuid4().hex[:12]}"

        if report_type == "Financial":
            if start_date is None or end_date is None:
                raise ValueError("Select the financial report dates.")
            df = self._financial_totals(start_date, end_date)
        else:
            df = self._inventory_data(file_format)

        file_ext = "xlsx" if file_format.upper() == "EXCEL" else file_format.lower()
        file_path = os.path.join(self.reports_dir, f"{report_name}.{file_ext}")
        report = GeneratedReport(
            report_type=report_type, report_name=report_name, generated_by=generated_by,
            file_path=file_path, status="Completed",
        )
        try:
            if file_format.upper() == "CSV":
                df.to_csv(file_path, index=False)
            elif file_format.upper() == "EXCEL":
                df.to_excel(file_path, index=False, engine="openpyxl")
            elif file_format.upper() == "PDF":
                self._generate_pdf(file_path, report_type, df)
            elif file_format.upper() == "HTML":
                df.to_html(file_path, index=False, classes='table table-striped', border=0)
            else:
                raise ValueError(f"Unsupported report format: {file_format}")
            self.db.add(report)
            self.db.commit()
        except Exception:
            self.db.rollback()
            if os.path.isfile(file_path):
                os.remove(file_path)
            raise
        self.db.refresh(report)
        return report

    def _financial_totals(self, start_date: date, end_date: date) -> pd.DataFrame:
        start = datetime.combine(start_date, datetime.min.time())
        end = datetime.combine(end_date + timedelta(days=1), datetime.min.time())
        sales_count, sales = self.db.query(func.count(Sale.id), func.coalesce(func.sum(Sale.total_price), 0)).filter(
            Sale.sale_date >= start, Sale.sale_date < end,
        ).one()
        expense_count, expenses = self.db.query(func.count(Expense.id), func.coalesce(func.sum(Expense.amount), 0)).filter(
            Expense.expense_date >= start, Expense.expense_date < end,
        ).one()
        return pd.DataFrame([
            ("Start date (UTC)", start_date.isoformat()),
            ("End date (UTC, inclusive)", end_date.isoformat()),
            ("Recorded sales (INR)", f"{sales:.2f}"),
            ("Recorded expenses (INR)", f"{expenses:.2f}"),
            ("Sales less recorded expenses (INR)", f"{sales - expenses:.2f}"),
            ("Sales records", str(sales_count)),
            ("Expense records", str(expense_count)),
        ], columns=["Metric", "Value"])

    def _inventory_data(self, file_format: str) -> pd.DataFrame:
        products = self.db.query(Product).all()
        stock = self.stock_totals()
        data = []
        for p in products:
            inv_rec = self.db.query(InventoryRecommendation).filter(
                InventoryRecommendation.product_id == p.id
            ).order_by(InventoryRecommendation.created_at.desc()).first()
            
            data.append({
                "SKU": p.sku,
                "Product Name": p.name,
                "Category": p.category,
                "Unit Price (INR)": p.price,
                "Current Stock": stock.get(p.id, 0),
                "Safety Stock Buffer": inv_rec.safety_stock if inv_rec else 0,
                "Recommended Quantity": inv_rec.recommended_order_quantity if inv_rec else 0
            })
            
        fields = ["SKU", "Product Name", "Category", "Unit Price (INR)", "Current Stock", "Safety Stock Buffer", "Recommended Quantity"]
        df = pd.DataFrame(data, columns=fields)
        if file_format.upper() in {"CSV", "EXCEL"}:
            for field in fields[:3]:
                df[field] = df[field].map(
                    lambda value: "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else value
                )
        return df

    def _generate_pdf(self, file_path: str, title: str, df: pd.DataFrame):
        doc = SimpleDocTemplate(
            file_path, 
            pagesize=letter,
            rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36
        )
        styles = getSampleStyleSheet()
        story = []
        
        # Styled Title
        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Heading1'],
            fontSize=22,
            textColor=colors.HexColor('#0F172A'),
            spaceAfter=15
        )
        story.append(Paragraph(f"NeuroStackX (NSX) - {title} Report", title_style))
        story.append(Spacer(1, 8))
        
        # Meta info
        meta_style = ParagraphStyle(
            'ReportMeta',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#475569'),
            spaceAfter=15
        )
        story.append(Paragraph(f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} (UTC) | Generated By: System", meta_style))
        story.append(Spacer(1, 10))
        
        # Add summary table or statistics
        if title == "Financial":
            summary_text = "Recorded sales and expenses for the selected date range. Sales less expenses excludes any costs beyond the recorded expenses."
            pdf_df = df
        else:
            total_stock = int(df["Current Stock"].sum())
            summary_text = f"This report covers {len(df)} registered warehouse items with {total_stock} on-hand units."
            pdf_df = df[["SKU", "Product Name", "Category", "Unit Price (INR)", "Current Stock"]]
        story.append(Paragraph(summary_text, styles['Normal']))
        story.append(Spacer(1, 15))
        
        # Add table
        # Shorten table columns to fit letter page width safely
        
        table_data = [list(pdf_df.columns)]
        for _, row in pdf_df.iterrows():
            table_data.append([str(v) for v in row.values])
            
        t = Table(table_data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1E293B')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 9),
            ('BOTTOMPADDING', (0,0), (-1,0), 6),
            ('TOPPADDING', (0,0), (-1,0), 6),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
            ('FONTSIZE', (0,1), (-1,-1), 8),
            ('BOTTOMPADDING', (0,1), (-1,-1), 4),
            ('TOPPADDING', (0,1), (-1,-1), 4),
        ]))
        story.append(t)
        
        doc.build(story)
