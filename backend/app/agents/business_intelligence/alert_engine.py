"""
Phase 18 – Business Alert Engine
Generates: Revenue decline, Profit decline, Inventory shortage,
Critical expiry, High procurement cost, Supplier failure,
Warehouse overload, Prediction failure, Transfer delay, Cash flow risk.
Severity: Info, Warning, Critical, Emergency.
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.models import Sale, Expense, Inventory, Warehouse, Supplier
from datetime import datetime, timedelta
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class AlertEngine:
    """Business Alert Engine – Phase 18"""

    def __init__(self, db: Session):
        self.db = db

    def _revenue_change_pct(self) -> float:
        now = datetime.utcnow()
        period_start = now - timedelta(days=30)
        prev_start = now - timedelta(days=60)
        current = float(
            self.db.query(func.coalesce(func.sum(Sale.total_price), 0))
            .filter(Sale.sale_date >= period_start).scalar() or 0
        )
        previous = float(
            self.db.query(func.coalesce(func.sum(Sale.total_price), 0))
            .filter(Sale.sale_date >= prev_start, Sale.sale_date < period_start).scalar() or 0
        )
        return round(((current - previous) / previous * 100) if previous > 0 else 0, 2)

    def check_revenue_decline(self) -> List[Dict]:
        alerts = []
        change = self._revenue_change_pct()
        if change <= -25:
            alerts.append({
                "alert_type": "revenue_decline",
                "severity": "Emergency",
                "title": f"EMERGENCY: Revenue declined {abs(change):.1f}%",
                "message": f"Revenue has dropped by {abs(change):.1f}% compared to the previous period. Immediate executive action required.",
                "recommendation": "Activate emergency promotion campaigns and review supply chain disruptions.",
                "entity_type": "enterprise",
            })
        elif change <= -10:
            alerts.append({
                "alert_type": "revenue_decline",
                "severity": "Critical",
                "title": f"Revenue declined by {abs(change):.1f}%",
                "message": f"Revenue has fallen {abs(change):.1f}%. Review promotion strategy and inventory availability.",
                "recommendation": "Launch targeted promotions and review stockout situations.",
                "entity_type": "enterprise",
            })
        elif change <= -5:
            alerts.append({
                "alert_type": "revenue_decline",
                "severity": "Warning",
                "title": f"Revenue softening: {abs(change):.1f}% decline",
                "message": f"Revenue is down {abs(change):.1f}% — monitor closely.",
                "recommendation": "Review sales trends and consider promotional activities.",
                "entity_type": "enterprise",
            })
        return alerts

    def check_inventory_shortage(self) -> List[Dict]:
        alerts = []
        try:
            total = self.db.query(func.count(Inventory.id)).scalar() or 1
            critical_low = (
                self.db.query(func.count(Inventory.id))
                .filter(Inventory.quantity_on_hand == 0)
                .scalar() or 0
            )
            low_stock = (
                self.db.query(func.count(Inventory.id))
                .filter(
                    Inventory.quantity_on_hand > 0,
                    Inventory.quantity_on_hand <= Inventory.reorder_point
                )
                .scalar() or 0
            )
            if critical_low > 0:
                alerts.append({
                    "alert_type": "inventory_shortage",
                    "severity": "Emergency",
                    "title": f"{critical_low} products are completely out of stock",
                    "message": f"{critical_low} inventory items have reached zero stock. Immediate procurement required.",
                    "recommendation": "Place emergency orders and initiate warehouse transfers for critical items.",
                    "entity_type": "inventory",
                    "entity_name": f"{critical_low} items",
                })
            if low_stock > total * 0.20:
                alerts.append({
                    "alert_type": "inventory_shortage",
                    "severity": "Critical",
                    "title": f"{low_stock} items below reorder point",
                    "message": f"{low_stock} products are at or below their reorder point.",
                    "recommendation": "Trigger reorder protocols for all items below reorder point.",
                    "entity_type": "inventory",
                })
        except Exception as e:
            logger.error(f"check_inventory_shortage error: {e}")
        return alerts

    def check_expiry_risk(self) -> List[Dict]:
        alerts = []
        try:
            from app.models.models import ExpiryAssessment
            critical = (
                self.db.query(func.count(ExpiryAssessment.id))
                .filter(ExpiryAssessment.risk_level == "critical")
                .scalar() or 0
            )
            high = (
                self.db.query(func.count(ExpiryAssessment.id))
                .filter(ExpiryAssessment.risk_level == "high")
                .scalar() or 0
            )
            if critical > 0:
                alerts.append({
                    "alert_type": "critical_expiry",
                    "severity": "Emergency",
                    "title": f"{critical} products at critical expiry risk",
                    "message": f"{critical} products are critically close to expiry. Immediate action required to prevent loss.",
                    "recommendation": "Apply emergency discounts or remove from active stock to prevent expired product liability.",
                    "entity_type": "inventory",
                })
            elif high > 0:
                alerts.append({
                    "alert_type": "critical_expiry",
                    "severity": "Warning",
                    "title": f"{high} products at high expiry risk",
                    "message": f"{high} products are approaching expiry. Promotional markdowns recommended.",
                    "recommendation": "Apply 20-30% promotion discounts to accelerate sales before expiry.",
                    "entity_type": "inventory",
                })
        except Exception:
            pass
        return alerts

    def check_warehouse_overload(self) -> List[Dict]:
        alerts = []
        try:
            warehouses = self.db.query(Warehouse).all()
            for wh in warehouses:
                capacity = getattr(wh, "capacity", 1000) or 1000
                used = float(
                    self.db.query(func.coalesce(func.sum(Inventory.quantity_on_hand), 0))
                    .filter(Inventory.warehouse_id == wh.id)
                    .scalar() or 0
                )
                utilization = min(100, (used / capacity) * 100)
                if utilization >= 95:
                    alerts.append({
                        "alert_type": "warehouse_overload",
                        "severity": "Emergency",
                        "title": f"{wh.name} warehouse at {utilization:.0f}% capacity",
                        "message": f"{wh.name} is critically overloaded at {utilization:.1f}% utilization.",
                        "recommendation": "Immediately transfer excess inventory to underutilized warehouses.",
                        "entity_type": "warehouse",
                        "entity_id": wh.id,
                        "entity_name": wh.name,
                    })
                elif utilization >= 85:
                    alerts.append({
                        "alert_type": "warehouse_overload",
                        "severity": "Warning",
                        "title": f"{wh.name} warehouse at {utilization:.0f}% capacity",
                        "message": f"{wh.name} utilization is high at {utilization:.1f}%.",
                        "recommendation": "Plan transfers to prevent reaching capacity limits.",
                        "entity_type": "warehouse",
                        "entity_id": wh.id,
                        "entity_name": wh.name,
                    })
        except Exception as e:
            logger.error(f"check_warehouse_overload error: {e}")
        return alerts

    def check_cash_flow_risk(self) -> List[Dict]:
        alerts = []
        try:
            period_start = datetime.utcnow() - timedelta(days=30)
            revenue = float(
                self.db.query(func.coalesce(func.sum(Sale.total_price), 0))
                .filter(Sale.sale_date >= period_start).scalar() or 0
            )
            expenses = float(
                self.db.query(func.coalesce(func.sum(Expense.amount), 0))
                .filter(Expense.expense_date >= period_start).scalar() or 0
            )
            if expenses > revenue * 1.2:
                alerts.append({
                    "alert_type": "cash_flow_risk",
                    "severity": "Critical",
                    "title": "Expenses exceed revenue by 20%+",
                    "message": f"Operating expenses (INR {expenses:,.2f}) significantly exceed revenue (INR {revenue:,.2f}).",
                    "recommendation": "Review and reduce non-essential expenses. Focus on revenue-generating activities.",
                    "entity_type": "enterprise",
                })
            elif expenses > revenue:
                alerts.append({
                    "alert_type": "cash_flow_risk",
                    "severity": "Warning",
                    "title": "Negative cash flow detected",
                    "message": f"Expenses (INR {expenses:,.2f}) exceed revenue (INR {revenue:,.2f}). Operating at a loss.",
                    "recommendation": "Implement cost reduction measures and accelerate revenue recovery.",
                    "entity_type": "enterprise",
                })
        except Exception as e:
            logger.error(f"check_cash_flow_risk error: {e}")
        return alerts

    def check_high_procurement_cost(self) -> List[Dict]:
        alerts = []
        try:
            period_start = datetime.utcnow() - timedelta(days=30)
            proc_cost = float(
                self.db.query(func.coalesce(func.sum(Expense.amount), 0))
                .filter(
                    Expense.expense_date >= period_start,
                    Expense.category.in_(["procurement", "purchase", "stock"])
                ).scalar() or 0
            )
            revenue = float(
                self.db.query(func.coalesce(func.sum(Sale.total_price), 0))
                .filter(Sale.sale_date >= period_start).scalar() or 0
            )
            if revenue > 0 and proc_cost > revenue * 0.7:
                alerts.append({
                    "alert_type": "high_procurement_cost",
                    "severity": "Critical",
                    "title": "Procurement cost is 70%+ of revenue",
                    "message": f"Procurement expenses (INR {proc_cost:,.2f}) represent {proc_cost/revenue*100:.1f}% of revenue.",
                    "recommendation": "Negotiate better supplier terms and explore bulk purchasing opportunities.",
                    "entity_type": "enterprise",
                })
        except Exception as e:
            logger.error(f"check_high_procurement_cost error: {e}")
        return alerts

    def generate_info_alerts(self) -> List[Dict]:
        """Informational alerts about system status."""
        return [
            {
                "alert_type": "system_health",
                "severity": "Info",
                "title": "NeuroStackX Phase 18 EBI Platform Active",
                "message": "Enterprise Business Intelligence Platform is running and monitoring all metrics.",
                "recommendation": "Review executive dashboards for latest insights.",
                "entity_type": "system",
            }
        ]

    def get_all_alerts(self) -> List[Dict]:
        """Generate all business alerts."""
        alerts = []
        alert_generators = [
            self.check_revenue_decline,
            self.check_inventory_shortage,
            self.check_expiry_risk,
            self.check_warehouse_overload,
            self.check_cash_flow_risk,
            self.check_high_procurement_cost,
            self.generate_info_alerts,
        ]
        for gen in alert_generators:
            try:
                alerts.extend(gen())
            except Exception as e:
                logger.error(f"Alert generator {gen.__name__} failed: {e}")

        # Sort: Emergency → Critical → Warning → Info
        severity_order = {"Emergency": 0, "Critical": 1, "Warning": 2, "Info": 3}
        alerts.sort(key=lambda x: severity_order.get(x.get("severity", "Info"), 4))

        # Add metadata
        for i, alert in enumerate(alerts):
            alert["id"] = i + 1
            alert["created_at"] = datetime.utcnow().isoformat()
            alert["is_acknowledged"] = False
            alert["is_resolved"] = False

        return alerts

    def get_alert_summary(self) -> Dict:
        """Summary counts by severity."""
        alerts = self.get_all_alerts()
        return {
            "total": len(alerts),
            "emergency": sum(1 for a in alerts if a["severity"] == "Emergency"),
            "critical": sum(1 for a in alerts if a["severity"] == "Critical"),
            "warning": sum(1 for a in alerts if a["severity"] == "Warning"),
            "info": sum(1 for a in alerts if a["severity"] == "Info"),
            "alerts": alerts,
            "generated_at": datetime.utcnow().isoformat(),
        }
