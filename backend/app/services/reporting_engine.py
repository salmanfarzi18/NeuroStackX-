import os
import pandas as pd
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy.orm import Session
from app.models.models import GeneratedReport, Product, ExecutiveDecision, InventoryRecommendation
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

class ReportingEngine:
    def __init__(self, db: Session):
        self.db = db
        # Save in c:\project\Multi-Agent AI-Powered Warehouse\backend\reports
        self.reports_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "reports"
        )
        os.makedirs(self.reports_dir, exist_ok=True)

    def generate_executive_summary_json(self) -> dict:
        """
        Compiles an executive summary structure of warehouse status.
        """
        products = self.db.query(Product).all()
        decisions = self.db.query(ExecutiveDecision).all()
        
        total_value = sum(((p.inventory.quantity_on_hand if p.inventory else 0) * p.price) for p in products)
        stockout_risk_count = sum(1 for p in products if (p.inventory.quantity_on_hand if p.inventory else 0) <= 15)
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

    def generate_report_file(self, report_type: str, file_format: str, generated_by: str = "System") -> GeneratedReport:
        """
        Generates a file report (CSV, EXCEL, or PDF) for the warehouse state,
        stores the file in the reports directory, and records metadata in the database.
        """
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        report_name = f"{report_type}_Report_{timestamp}_{uuid4().hex[:12]}"
        
        # Gather data from database
        products = self.db.query(Product).all()
        data = []
        for p in products:
            inv_rec = self.db.query(InventoryRecommendation).filter(
                InventoryRecommendation.product_id == p.id
            ).order_by(InventoryRecommendation.created_at.desc()).first()
            
            data.append({
                "SKU": p.sku,
                "Product Name": p.name,
                "Category": p.category,
                "Unit Price ($)": p.price,
                "Current Stock": p.inventory.quantity_on_hand if p.inventory else 0,
                "Safety Stock Buffer": inv_rec.safety_stock if inv_rec else 0,
                "Recommended Quantity": inv_rec.recommended_order_quantity if inv_rec else 0
            })
            
        fields = ["SKU", "Product Name", "Category", "Unit Price ($)", "Current Stock", "Safety Stock Buffer", "Recommended Quantity"]
        df = pd.DataFrame(data, columns=fields)
        if file_format.upper() in {"CSV", "EXCEL"}:
            for field in fields[:3]:
                df[field] = df[field].map(
                    lambda value: "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else value
                )
        file_ext = file_format.lower()
        if file_ext == "excel":
            file_ext = "xlsx"
            
        file_name = f"{report_name}.{file_ext}"
        file_path = os.path.join(self.reports_dir, file_name)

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

        report = GeneratedReport(
            report_type=report_type,
            report_name=report_name,
            generated_by=generated_by,
            file_path=file_path,
            status="Completed"
        )
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        return report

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
        total_items = len(df)
        total_stock = int(df["Current Stock"].sum())
        
        summary_text = f"This report covers {total_items} registered warehouse items with {total_stock} on-hand units."
        story.append(Paragraph(summary_text, styles['Normal']))
        story.append(Spacer(1, 15))
        
        # Add table
        # Shorten table columns to fit letter page width safely
        pdf_df = df[["SKU", "Product Name", "Category", "Unit Price ($)", "Current Stock"]]
        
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
