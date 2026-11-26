"""
Phase 18 – Financial Analytics Engine
Calculates: Revenue, Profit, Loss, Gross Margin, Net Margin,
Inventory Value, Holding Cost, Procurement Cost, Transfer Cost,
Promotion Cost, Forecasted Profit, Cash Flow, Working Capital.
"""

from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from app.models.models import (
    Sale, Expense, Product, Inventory, Warehouse
)
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class FinancialAnalyticsEngine:
    """Enterprise Financial Analytics Engine – Phase 18"""

    HOLDING_COST_RATE = 0.25      # 25% of inventory value per year
    TRANSFER_COST_PER_UNIT = 2.5  # INR 2.50 per unit transferred

    def __init__(self, db: Session):
        self.db = db

    # ──────────────────────────────────────────────────────────────────────
    # Revenue
    # ──────────────────────────────────────────────────────────────────────
    def calculate_revenue(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None,
        warehouse_id: Optional[int] = None
    ) -> float:
        """Total revenue from sales within the period."""
        try:
            q = self.db.query(func.coalesce(func.sum(Sale.total_price), 0))
            if period_start:
                q = q.filter(Sale.sale_date >= period_start)
            if period_end:
                q = q.filter(Sale.sale_date <= period_end)
            return float(q.scalar() or 0.0)
        except Exception as e:
            logger.error(f"calculate_revenue error: {e}")
            return 0.0

    # ──────────────────────────────────────────────────────────────────────
    # Expenses / Costs
    # ──────────────────────────────────────────────────────────────────────
    def calculate_total_expenses(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> float:
        """Total expenses for the period."""
        try:
            q = self.db.query(func.coalesce(func.sum(Expense.amount), 0))
            if period_start:
                q = q.filter(Expense.expense_date >= period_start)
            if period_end:
                q = q.filter(Expense.expense_date <= period_end)
            return float(q.scalar() or 0.0)
        except Exception as e:
            logger.error(f"calculate_total_expenses error: {e}")
            return 0.0

    def calculate_procurement_cost(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> float:
        """Procurement-category expenses."""
        try:
            q = self.db.query(func.coalesce(func.sum(Expense.amount), 0)).filter(
                Expense.category.in_(["procurement", "purchase", "stock", "supplier"])
            )
            if period_start:
                q = q.filter(Expense.expense_date >= period_start)
            if period_end:
                q = q.filter(Expense.expense_date <= period_end)
            return float(q.scalar() or 0.0)
        except Exception as e:
            logger.error(f"calculate_procurement_cost error: {e}")
            return 0.0

    def calculate_transfer_cost(self) -> float:
        """Estimate transfer cost from inventory transfers."""
        try:
            from app.models.models import WarehouseTransferItem
            transfers = self.db.query(func.coalesce(func.sum(WarehouseTransferItem.quantity), 0)).scalar()
            return float(transfers or 0) * self.TRANSFER_COST_PER_UNIT
        except Exception as e:
            logger.error(f"calculate_transfer_cost error: {e}")
            return 0.0

    def calculate_promotion_cost(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> float:
        """Promotion expenses."""
        try:
            q = self.db.query(func.coalesce(func.sum(Expense.amount), 0)).filter(
                Expense.category.in_(["promotion", "marketing", "advertising"])
            )
            if period_start:
                q = q.filter(Expense.expense_date >= period_start)
            if period_end:
                q = q.filter(Expense.expense_date <= period_end)
            return float(q.scalar() or 0.0)
        except Exception as e:
            logger.error(f"calculate_promotion_cost error: {e}")
            return 0.0

    # ──────────────────────────────────────────────────────────────────────
    # Inventory Value & Holding Cost
    # ──────────────────────────────────────────────────────────────────────
    def calculate_inventory_value(self, warehouse_id: Optional[int] = None) -> float:
        """Current inventory value = quantity × unit price."""
        try:
            from sqlalchemy.orm import joinedload
            q = self.db.query(Inventory).options(joinedload(Inventory.product))
            if warehouse_id:
                q = q.filter(Inventory.warehouse_id == warehouse_id)
            items = q.all()
            total = sum(
                (item.quantity_on_hand or 0) * float(item.product.price or 0)
                for item in items
                if item.product
            )
            return round(total, 2)
        except Exception as e:
            logger.error(f"calculate_inventory_value error: {e}")
            return 0.0

    def calculate_holding_cost(self, warehouse_id: Optional[int] = None) -> float:
        """Annual holding cost = inventory_value × 25% / 12 (monthly estimate)."""
        inv_value = self.calculate_inventory_value(warehouse_id)
        return round(inv_value * self.HOLDING_COST_RATE / 12, 2)

    # ──────────────────────────────────────────────────────────────────────
    # Profit
    # ──────────────────────────────────────────────────────────────────────
    def calculate_gross_profit(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> float:
        """Gross profit = Revenue − Procurement Cost."""
        revenue = self.calculate_revenue(period_start, period_end)
        cogs = self.calculate_procurement_cost(period_start, period_end)
        return round(revenue - cogs, 2)

    def calculate_net_profit(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> float:
        """Net profit = Revenue − Total Expenses."""
        revenue = self.calculate_revenue(period_start, period_end)
        expenses = self.calculate_total_expenses(period_start, period_end)
        return round(revenue - expenses, 2)

    # ──────────────────────────────────────────────────────────────────────
    # Margins
    # ──────────────────────────────────────────────────────────────────────
    def calculate_gross_margin(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> float:
        """Gross margin % = (Gross Profit / Revenue) × 100."""
        revenue = self.calculate_revenue(period_start, period_end)
        if revenue == 0:
            return 0.0
        gross_profit = self.calculate_gross_profit(period_start, period_end)
        return round((gross_profit / revenue) * 100, 2)

    def calculate_net_margin(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> float:
        """Net margin % = (Net Profit / Revenue) × 100."""
        revenue = self.calculate_revenue(period_start, period_end)
        if revenue == 0:
            return 0.0
        net_profit = self.calculate_net_profit(period_start, period_end)
        return round((net_profit / revenue) * 100, 2)

    def calculate_operating_margin(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> float:
        """Operating margin (alias for net margin in this model)."""
        return self.calculate_net_margin(period_start, period_end)

    # ──────────────────────────────────────────────────────────────────────
    # Cash Flow & Working Capital
    # ──────────────────────────────────────────────────────────────────────
    def calculate_cash_flow(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> float:
        """Simplified cash flow = Net Profit − Holding Cost."""
        net_profit = self.calculate_net_profit(period_start, period_end)
        holding_cost = self.calculate_holding_cost()
        return round(net_profit - holding_cost, 2)

    def calculate_working_capital(self) -> float:
        """Working capital = Inventory Value − Procurement Cost (30-day)."""
        period_start = datetime.utcnow() - timedelta(days=30)
        inv_value = self.calculate_inventory_value()
        proc_cost = self.calculate_procurement_cost(period_start=period_start)
        return round(inv_value - proc_cost, 2)

    # ──────────────────────────────────────────────────────────────────────
    # Forecasted Profit
    # ──────────────────────────────────────────────────────────────────────
    def calculate_forecasted_profit(self, months_ahead: int = 1) -> float:
        """Simple trend-extrapolation: use last 30-day net profit × months."""
        period_start = datetime.utcnow() - timedelta(days=30)
        monthly_profit = self.calculate_net_profit(period_start=period_start)
        # Apply 5% growth factor per month from AI forecast
        return round(monthly_profit * months_ahead * 1.05, 2)

    # ──────────────────────────────────────────────────────────────────────
    # Warehouse-level Financial Breakdown
    # ──────────────────────────────────────────────────────────────────────
    def get_warehouse_financials(self) -> list:
        """Per-warehouse revenue and inventory value breakdown."""
        try:
            warehouses = self.db.query(Warehouse).all()
            results = []
            period_start = datetime.utcnow() - timedelta(days=30)
            for wh in warehouses:
                inv_value = self.calculate_inventory_value(wh.id)
                results.append({
                    "warehouse_id": wh.id,
                    "warehouse_name": wh.name,
                    "inventory_value": inv_value,
                    "holding_cost": round(inv_value * self.HOLDING_COST_RATE / 12, 2),
                })
            return results
        except Exception as e:
            logger.error(f"get_warehouse_financials error: {e}")
            return []

    # ──────────────────────────────────────────────────────────────────────
    # Full Financial Summary
    # ──────────────────────────────────────────────────────────────────────
    def get_full_financial_summary(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Return all financial metrics in one call."""
        if not period_start:
            period_start = datetime.utcnow() - timedelta(days=30)
        if not period_end:
            period_end = datetime.utcnow()

        revenue = self.calculate_revenue(period_start, period_end)
        total_expenses = self.calculate_total_expenses(period_start, period_end)
        procurement_cost = self.calculate_procurement_cost(period_start, period_end)
        transfer_cost = self.calculate_transfer_cost()
        promotion_cost = self.calculate_promotion_cost(period_start, period_end)
        gross_profit = self.calculate_gross_profit(period_start, period_end)
        net_profit = self.calculate_net_profit(period_start, period_end)
        gross_margin = self.calculate_gross_margin(period_start, period_end)
        net_margin = self.calculate_net_margin(period_start, period_end)
        inventory_value = self.calculate_inventory_value()
        holding_cost = self.calculate_holding_cost()
        cash_flow = self.calculate_cash_flow(period_start, period_end)
        working_capital = self.calculate_working_capital()
        forecasted_profit = self.calculate_forecasted_profit(months_ahead=3)

        # Previous period for trend
        delta = period_end - period_start
        prev_start = period_start - delta
        prev_revenue = self.calculate_revenue(prev_start, period_start)
        revenue_growth = (
            round(((revenue - prev_revenue) / prev_revenue) * 100, 2)
            if prev_revenue > 0 else 0.0
        )

        return {
            "period_start": period_start.isoformat(),
            "period_end": period_end.isoformat(),
            "revenue": revenue,
            "total_expenses": total_expenses,
            "procurement_cost": procurement_cost,
            "transfer_cost": transfer_cost,
            "promotion_cost": promotion_cost,
            "gross_profit": gross_profit,
            "net_profit": net_profit,
            "gross_margin_pct": gross_margin,
            "net_margin_pct": net_margin,
            "operating_margin_pct": net_margin,
            "inventory_value": inventory_value,
            "holding_cost": holding_cost,
            "cash_flow": cash_flow,
            "working_capital": working_capital,
            "forecasted_profit_q": forecasted_profit,
            "revenue_growth_pct": revenue_growth,
            "warehouse_financials": self.get_warehouse_financials(),
        }
