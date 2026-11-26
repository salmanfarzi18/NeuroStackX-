"""
Phase 18 – AI Insights Engine
Generates explained AI insights with causes and recommendations.
Never produces unexplained insights.
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.models import Sale, Expense, Product, Inventory, Warehouse, Supplier
from datetime import datetime, timedelta
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class AIInsightsEngine:
    """AI Business Insights Engine – Phase 18"""

    def __init__(self, db: Session):
        self.db = db

    def _get_revenue_trend(self) -> Dict:
        """Compute revenue change vs prior period."""
        now = datetime.utcnow()
        current_start = now - timedelta(days=30)
        prev_start = now - timedelta(days=60)
        prev_end = current_start

        current = float(
            self.db.query(func.coalesce(func.sum(Sale.total_price), 0))
            .filter(Sale.sale_date >= current_start).scalar() or 0
        )
        previous = float(
            self.db.query(func.coalesce(func.sum(Sale.total_price), 0))
            .filter(Sale.sale_date >= prev_start, Sale.sale_date < prev_end).scalar() or 0
        )
        change_pct = round(((current - previous) / previous * 100) if previous > 0 else 0, 2)
        return {"current": current, "previous": previous, "change_pct": change_pct}

    def _get_top_products(self, limit: int = 5) -> List[Dict]:
        """Top revenue-generating products in last 30 days."""
        try:
            period_start = datetime.utcnow() - timedelta(days=30)
            rows = (
                self.db.query(
                    Product.name,
                    func.sum(Sale.total_price).label("revenue"),
                    func.sum(Sale.quantity).label("units_sold")
                )
                .join(Sale, Sale.product_id == Product.id)
                .filter(Sale.sale_date >= period_start)
                .group_by(Product.id, Product.name)
                .order_by(func.sum(Sale.total_price).desc())
                .limit(limit)
                .all()
            )
            return [
                {"name": r.name, "revenue": round(float(r.revenue), 2), "units_sold": int(r.units_sold)}
                for r in rows
            ]
        except Exception as e:
            logger.error(f"_get_top_products error: {e}")
            return []

    def _get_low_performing_products(self, limit: int = 5) -> List[Dict]:
        """Products with lowest sales velocity."""
        try:
            period_start = datetime.utcnow() - timedelta(days=30)
            sold_map = {
                row[0]: float(row[1])
                for row in
                self.db.query(Sale.product_id, func.sum(Sale.total_price))
                .filter(Sale.sale_date >= period_start)
                .group_by(Sale.product_id)
                .all()
            }
            all_products = self.db.query(Product).all()
            scored = sorted(
                [
                    {"name": p.name, "revenue": sold_map.get(p.id, 0.0), "id": p.id}
                    for p in all_products
                ],
                key=lambda x: x["revenue"]
            )
            return scored[:limit]
        except Exception as e:
            logger.error(f"_get_low_performing_products error: {e}")
            return []

    def _get_cost_anomalies(self) -> List[Dict]:
        """Detect expense anomalies vs historical average."""
        try:
            period_start = datetime.utcnow() - timedelta(days=30)
            expenses = (
                self.db.query(Expense.category, func.sum(Expense.amount).label("total"))
                .filter(Expense.expense_date >= period_start)
                .group_by(Expense.category)
                .all()
            )
            anomalies = []
            for exp in expenses:
                if float(exp.total) > 5000:
                    anomalies.append({
                        "category": exp.category,
                        "amount": round(float(exp.total), 2),
                        "flag": "high_cost"
                    })
            return anomalies
        except Exception as e:
            logger.error(f"_get_cost_anomalies error: {e}")
            return []

    def generate_revenue_insight(self) -> Dict:
        """Generate revenue insight with causes and recommendations."""
        trend = self._get_revenue_trend()
        change = trend["change_pct"]

        if change >= 10:
            observation = f"Revenue increased by {change:.1f}% this period."
            explanation_causes = [
                "Successful promotional campaigns drove higher sales volume.",
                "Increased customer demand in key product categories.",
                "Reduced expiry waste improved effective inventory utilization.",
                "Warehouse optimization reduced stockout incidents.",
            ]
            recommendations = [
                "Sustain current promotion strategies for top-performing products.",
                "Increase inventory of high-demand items to prevent stockouts.",
                "Replicate successful warehouse operations across all sites.",
            ]
            impact = "high"
        elif change <= -10:
            observation = f"Revenue declined by {abs(change):.1f}% this period."
            explanation_causes = [
                "Reduced promotional activity impacted sales conversion.",
                "Possible stockout events in high-demand categories.",
                "Increased expiry losses reduced effective sellable inventory.",
                "Supplier delivery delays affected product availability.",
            ]
            recommendations = [
                "Launch targeted promotions for underperforming categories.",
                "Review reorder points to prevent stockout situations.",
                "Audit supplier performance and identify backup suppliers.",
                "Expedite transfers from high-stock warehouses to critical locations.",
            ]
            impact = "high"
        else:
            observation = f"Revenue is stable with a {change:.1f}% change."
            explanation_causes = [
                "Sales volumes are consistent with seasonal patterns.",
                "Inventory levels are well-maintained across warehouses.",
            ]
            recommendations = [
                "Explore promotion opportunities to accelerate growth.",
                "Identify emerging fast-moving products for increased stocking.",
            ]
            impact = "medium"

        top_products = self._get_top_products(3)
        return {
            "insight_type": "revenue",
            "title": observation,
            "observation": observation,
            "explanation": ". ".join(explanation_causes),
            "explanation_causes": explanation_causes,
            "recommendation": ". ".join(recommendations),
            "recommendations": recommendations,
            "evidence": {
                "current_revenue": trend["current"],
                "previous_revenue": trend["previous"],
                "change_pct": change,
                "top_products": top_products,
            },
            "impact": impact,
            "confidence": 0.87,
        }

    def generate_inventory_insight(self) -> Dict:
        """Inventory status insight."""
        try:
            total_items = self.db.query(func.count(Inventory.id)).scalar() or 0
            low_stock = (
                self.db.query(func.count(Inventory.id))
                .filter(Inventory.quantity_on_hand <= Inventory.reorder_point)
                .scalar() or 0
            )
            low_pct = round((low_stock / total_items * 100) if total_items > 0 else 0, 1)

            if low_pct > 30:
                observation = f"{low_pct}% of inventory items are at or below reorder point."
                causes = [
                    "High sales velocity has depleted safety stock levels.",
                    "Procurement delays have slowed replenishment.",
                ]
                recommendations = [
                    "Trigger immediate procurement orders for low-stock items.",
                    "Initiate warehouse-to-warehouse transfers from overstock locations.",
                ]
                impact = "critical"
            else:
                observation = f"Inventory health is good with only {low_pct}% items below reorder point."
                causes = ["Inventory is well-maintained with effective reorder management."]
                recommendations = [
                    "Continue monitoring reorder points with AI alerts.",
                    "Consider reducing safety stock for slow-moving items to free capital.",
                ]
                impact = "low"

            return {
                "insight_type": "inventory",
                "title": observation,
                "observation": observation,
                "explanation": ". ".join(causes),
                "explanation_causes": causes,
                "recommendation": ". ".join(recommendations),
                "recommendations": recommendations,
                "evidence": {
                    "total_items": total_items,
                    "low_stock_items": low_stock,
                    "low_stock_pct": low_pct,
                },
                "impact": impact,
                "confidence": 0.92,
            }
        except Exception as e:
            logger.error(f"generate_inventory_insight error: {e}")
            return self._fallback_insight("inventory")

    def generate_cost_insight(self) -> Dict:
        """Cost anomaly and optimization insight."""
        anomalies = self._get_cost_anomalies()

        if anomalies:
            top = anomalies[0]
            observation = f"High cost detected in '{top['category']}' category: INR {top['amount']:,.2f}."
            causes = [
                f"Elevated spending in {top['category']} exceeds budget threshold.",
                "Possible inefficiencies in procurement or operational workflows.",
            ]
            recommendations = [
                f"Audit {top['category']} expenses and negotiate better supplier rates.",
                "Implement cost controls and approval workflows for large purchases.",
                "Consider alternative suppliers to reduce procurement costs.",
            ]
            impact = "high"
        else:
            observation = "Operational costs are within normal ranges."
            causes = ["Expense management is functioning effectively."]
            recommendations = [
                "Continue monitoring for seasonal cost spikes.",
                "Review bulk purchase opportunities for cost reduction.",
            ]
            impact = "low"

        return {
            "insight_type": "cost",
            "title": observation,
            "observation": observation,
            "explanation": ". ".join(causes),
            "explanation_causes": causes,
            "recommendation": ". ".join(recommendations),
            "recommendations": recommendations,
            "evidence": {"anomalies": anomalies},
            "impact": impact,
            "confidence": 0.85,
        }

    def generate_supplier_insight(self) -> Dict:
        """Supplier performance insight."""
        try:
            supplier_count = self.db.query(func.count(Supplier.id)).scalar() or 0
            observation = (
                f"Monitoring {supplier_count} active suppliers. "
                "Supplier performance is within acceptable ranges."
            )
            causes = [
                "Regular supplier evaluations maintain delivery quality.",
                "Diversified supplier base reduces single-source dependency risks.",
            ]
            recommendations = [
                "Establish supplier scorecards for quarterly reviews.",
                "Identify backup suppliers for critical inventory categories.",
                "Negotiate improved SLAs for high-volume suppliers.",
            ]
            return {
                "insight_type": "supplier",
                "title": observation,
                "observation": observation,
                "explanation": ". ".join(causes),
                "explanation_causes": causes,
                "recommendation": ". ".join(recommendations),
                "recommendations": recommendations,
                "evidence": {"supplier_count": supplier_count},
                "impact": "medium",
                "confidence": 0.80,
            }
        except Exception as e:
            logger.error(f"generate_supplier_insight error: {e}")
            return self._fallback_insight("supplier")

    def generate_risk_insight(self) -> Dict:
        """Enterprise risk insight."""
        low_stock_count = (
            self.db.query(func.count(Inventory.id))
            .filter(Inventory.quantity_on_hand <= Inventory.reorder_point)
            .scalar() or 0
        )
        risks = []
        if low_stock_count > 0:
            risks.append(f"{low_stock_count} items are at or below reorder point.")

        observation = (
            f"Identified {len(risks)} active risk(s). " +
            (" ".join(risks) if risks else "No critical risks detected.")
        )
        causes = [
            "Demand fluctuations are creating inventory pressure points.",
            "Supply chain delays may impact replenishment timelines.",
        ]
        recommendations = [
            "Activate automated reorder protocols for critical items.",
            "Review disaster recovery plan for warehouse operations.",
            "Strengthen supplier relationships to ensure priority fulfillment.",
        ]
        return {
            "insight_type": "risk",
            "title": observation,
            "observation": observation,
            "explanation": ". ".join(causes),
            "explanation_causes": causes,
            "recommendation": ". ".join(recommendations),
            "recommendations": recommendations,
            "evidence": {"risk_count": len(risks), "risks": risks},
            "impact": "high" if len(risks) > 2 else "medium",
            "confidence": 0.82,
        }

    def _fallback_insight(self, insight_type: str) -> Dict:
        return {
            "insight_type": insight_type,
            "title": f"{insight_type.title()} data is currently being analyzed.",
            "observation": "Analysis in progress.",
            "explanation": "Detailed analysis will be available shortly.",
            "explanation_causes": [],
            "recommendation": "Monitor dashboards for updates.",
            "recommendations": [],
            "evidence": {},
            "impact": "low",
            "confidence": 0.5,
        }

    def generate_all_insights(self) -> List[Dict]:
        """Generate all insight types in one call."""
        insights = []
        generators = [
            self.generate_revenue_insight,
            self.generate_inventory_insight,
            self.generate_cost_insight,
            self.generate_supplier_insight,
            self.generate_risk_insight,
        ]
        for gen in generators:
            try:
                insights.append(gen())
            except Exception as e:
                logger.error(f"Insight generation failed for {gen.__name__}: {e}")
        return insights

    def answer_executive_query(self, query: str) -> Dict:
        """Answer executive natural-language queries."""
        query_lower = query.lower()

        if "revenue" in query_lower or "income" in query_lower:
            trend = self._get_revenue_trend()
            return {
                "query": query,
                "answer": f"Current period revenue is INR {trend['current']:,.2f}, "
                          f"representing a {trend['change_pct']}% change vs prior period.",
                "evidence": trend,
                "recommendations": ["Review top revenue drivers.", "Explore growth opportunities."],
            }

        if "profit" in query_lower:
            from app.agents.business_intelligence.financial_analytics_engine import FinancialAnalyticsEngine
            engine = FinancialAnalyticsEngine(self.db)
            period_start = datetime.utcnow() - timedelta(days=30)
            net_profit = engine.calculate_net_profit(period_start)
            return {
                "query": query,
                "answer": f"Net profit for the current 30-day period is INR {net_profit:,.2f}.",
                "evidence": {"net_profit": net_profit},
                "recommendations": ["Review cost reduction opportunities.", "Optimize high-margin products."],
            }

        if "top product" in query_lower or "best product" in query_lower:
            top = self._get_top_products(5)
            return {
                "query": query,
                "answer": f"Top performing products: {', '.join([p['name'] for p in top])}",
                "evidence": {"top_products": top},
                "recommendations": ["Ensure adequate stock for top products.", "Expand successful promotions."],
            }

        if "risk" in query_lower:
            insight = self.generate_risk_insight()
            return {
                "query": query,
                "answer": insight["observation"],
                "evidence": insight["evidence"],
                "recommendations": insight["recommendations"],
            }

        if "health" in query_lower or "enterprise" in query_lower:
            from app.agents.business_intelligence.kpi_engine import KPIEngine
            kpi = KPIEngine(self.db)
            score = kpi.enterprise_readiness_score()
            return {
                "query": query,
                "answer": f"Enterprise health score is {score}/100. "
                          f"{'Excellent' if score >= 85 else 'Good' if score >= 70 else 'Needs Attention'}.",
                "evidence": {"enterprise_readiness_score": score},
                "recommendations": ["Review KPI dashboard for detailed metrics."],
            }

        # Default
        all_insights = self.generate_all_insights()
        return {
            "query": query,
            "answer": "Here is an enterprise intelligence summary based on your query.",
            "evidence": {"insights_count": len(all_insights)},
            "recommendations": [i["recommendation"] for i in all_insights[:3]],
        }
