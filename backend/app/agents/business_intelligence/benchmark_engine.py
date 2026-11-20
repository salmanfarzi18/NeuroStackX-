"""
Phase 18 – Benchmark Engine
Warehouse vs Warehouse, Supplier vs Supplier, Period vs Period comparisons.
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.models import Sale, Expense, Inventory, Warehouse, Product, Supplier
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


class BenchmarkEngine:
    """Enterprise Benchmark Engine – Phase 18"""

    def __init__(self, db: Session):
        self.db = db

    def _warehouse_revenue(self, warehouse_id: int, period_days: int = 30) -> float:
        """Revenue attributed to a warehouse based on inventory location."""
        try:
            period_start = datetime.utcnow() - timedelta(days=period_days)
            product_ids = [
                i.product_id for i in
                self.db.query(Inventory).filter(Inventory.warehouse_id == warehouse_id).all()
            ]
            if not product_ids:
                return 0.0
            revenue = float(
                self.db.query(func.coalesce(func.sum(Sale.total_price), 0))
                .filter(Sale.product_id.in_(product_ids), Sale.sale_date >= period_start)
                .scalar() or 0
            )
            return round(revenue, 2)
        except Exception as e:
            logger.error(f"_warehouse_revenue error: {e}")
            return 0.0

    def _warehouse_inventory_value(self, warehouse_id: int) -> float:
        """Total inventory value for a warehouse."""
        try:
            items = (
                self.db.query(Inventory)
                .filter(Inventory.warehouse_id == warehouse_id)
                .all()
            )
            return round(sum(
                (i.quantity_on_hand or 0) * float(i.product.price or 0)
                for i in items if i.product
            ), 2)
        except Exception as e:
            logger.error(f"_warehouse_inventory_value error: {e}")
            return 0.0

    def _warehouse_utilization(self, warehouse_id: int) -> float:
        """Utilization % for a warehouse."""
        try:
            wh = self.db.query(Warehouse).filter(Warehouse.id == warehouse_id).first()
            if not wh:
                return 0.0
            capacity = getattr(wh, "capacity", 1000) or 1000
            used = float(
                self.db.query(func.coalesce(func.sum(Inventory.quantity_on_hand), 0))
                .filter(Inventory.warehouse_id == warehouse_id)
                .scalar() or 0
            )
            return round(min(100, (used / capacity) * 100), 2)
        except Exception as e:
            logger.error(f"_warehouse_utilization error: {e}")
            return 0.0

    def benchmark_warehouses(self) -> List[Dict]:
        """Compare all warehouses across key metrics."""
        warehouses = self.db.query(Warehouse).all()
        if len(warehouses) < 1:
            return []

        results = []
        for wh in warehouses:
            revenue = self._warehouse_revenue(wh.id)
            inv_value = self._warehouse_inventory_value(wh.id)
            utilization = self._warehouse_utilization(wh.id)
            results.append({
                "warehouse_id": wh.id,
                "warehouse_name": wh.name,
                "city": getattr(wh, "city", "N/A"),
                "revenue_30d": revenue,
                "inventory_value": inv_value,
                "utilization_pct": utilization,
                "rank": 0,  # Will be set after sorting
            })

        # Rank by revenue
        results.sort(key=lambda x: x["revenue_30d"], reverse=True)
        for i, r in enumerate(results):
            r["rank"] = i + 1
            r["revenue_rank"] = i + 1

        return results

    def benchmark_warehouse_pair(self, warehouse_a_id: int, warehouse_b_id: int) -> List[Dict]:
        """Head-to-head comparison between two warehouses."""
        wh_a = self.db.query(Warehouse).filter(Warehouse.id == warehouse_a_id).first()
        wh_b = self.db.query(Warehouse).filter(Warehouse.id == warehouse_b_id).first()
        if not wh_a or not wh_b:
            return []

        metrics = [
            ("Revenue (30d)", self._warehouse_revenue(warehouse_a_id), self._warehouse_revenue(warehouse_b_id), "USD"),
            ("Inventory Value", self._warehouse_inventory_value(warehouse_a_id), self._warehouse_inventory_value(warehouse_b_id), "USD"),
            ("Utilization %", self._warehouse_utilization(warehouse_a_id), self._warehouse_utilization(warehouse_b_id), "%"),
        ]

        results = []
        for metric_name, val_a, val_b, unit in metrics:
            delta = round(val_a - val_b, 2)
            delta_pct = round((delta / val_b * 100) if val_b > 0 else 0, 2)
            winner = wh_a.name if val_a >= val_b else wh_b.name
            results.append({
                "benchmark_type": "warehouse",
                "entity_a_id": warehouse_a_id,
                "entity_a_name": wh_a.name,
                "entity_b_id": warehouse_b_id,
                "entity_b_name": wh_b.name,
                "metric_name": metric_name,
                "entity_a_value": val_a,
                "entity_b_value": val_b,
                "winner": winner,
                "delta": delta,
                "delta_pct": delta_pct,
                "unit": unit,
            })
        return results

    def benchmark_periods(self) -> List[Dict]:
        """Compare current month vs previous month."""
        now = datetime.utcnow()
        current_start = now - timedelta(days=30)
        prev_start = now - timedelta(days=60)
        prev_end = current_start

        current_rev = float(
            self.db.query(func.coalesce(func.sum(Sale.total_price), 0))
            .filter(Sale.sale_date >= current_start).scalar() or 0
        )
        prev_rev = float(
            self.db.query(func.coalesce(func.sum(Sale.total_price), 0))
            .filter(Sale.sale_date >= prev_start, Sale.sale_date < prev_end).scalar() or 0
        )
        current_exp = float(
            self.db.query(func.coalesce(func.sum(Expense.amount), 0))
            .filter(Expense.expense_date >= current_start).scalar() or 0
        )
        prev_exp = float(
            self.db.query(func.coalesce(func.sum(Expense.amount), 0))
            .filter(Expense.expense_date >= prev_start, Expense.expense_date < prev_end).scalar() or 0
        )

        benchmarks = [
            ("Revenue", current_rev, prev_rev, "USD"),
            ("Expenses", current_exp, prev_exp, "USD"),
            ("Net Profit", current_rev - current_exp, prev_rev - prev_exp, "USD"),
        ]
        results = []
        for name, cur, prev, unit in benchmarks:
            delta = round(cur - prev, 2)
            delta_pct = round((delta / prev * 100) if prev > 0 else 0, 2)
            results.append({
                "benchmark_type": "period",
                "entity_a_name": "Current Month",
                "entity_b_name": "Previous Month",
                "metric_name": name,
                "entity_a_value": round(cur, 2),
                "entity_b_value": round(prev, 2),
                "winner": "Current Month" if cur >= prev else "Previous Month",
                "delta": delta,
                "delta_pct": delta_pct,
                "unit": unit,
                "trend": "up" if delta > 0 else "down" if delta < 0 else "stable",
            })
        return results

    def benchmark_suppliers(self) -> List[Dict]:
        """Rank suppliers by product revenue contribution."""
        try:
            period_start = datetime.utcnow() - timedelta(days=30)
            suppliers = self.db.query(Supplier).all()
            ranked = []
            for sup in suppliers:
                product_ids = [p.id for p in sup.products] if sup.products else []
                if not product_ids:
                    revenue = 0.0
                else:
                    revenue = float(
                        self.db.query(func.coalesce(func.sum(Sale.total_price), 0))
                        .filter(Sale.product_id.in_(product_ids), Sale.sale_date >= period_start)
                        .scalar() or 0
                    )
                ranked.append({
                    "supplier_id": sup.id,
                    "supplier_name": sup.name,
                    "revenue_30d": round(revenue, 2),
                    "product_count": len(product_ids),
                })
            ranked.sort(key=lambda x: x["revenue_30d"], reverse=True)
            for i, r in enumerate(ranked):
                r["rank"] = i + 1
            return ranked
        except Exception as e:
            logger.error(f"benchmark_suppliers error: {e}")
            return []

    def get_full_benchmark_report(self) -> Dict:
        """Complete benchmark report."""
        return {
            "warehouse_rankings": self.benchmark_warehouses(),
            "period_comparison": self.benchmark_periods(),
            "supplier_rankings": self.benchmark_suppliers(),
            "generated_at": datetime.utcnow().isoformat(),
        }
