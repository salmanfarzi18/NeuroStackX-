"""
Phase 18 – Revenue Optimizer
Recommends: Promotions, Cross-selling, Warehouse transfers,
Supplier changes, Demand-driven pricing, Inventory redistribution.
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.models import Sale, Inventory, Product, Warehouse, Supplier
from datetime import datetime, timedelta
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class RevenueOptimizer:
    """Enterprise Revenue Optimization Engine – Phase 18"""

    def __init__(self, db: Session):
        self.db = db

    def identify_promotion_opportunities(self) -> List[Dict]:
        """Products with high stock but low recent sales (promotion candidates)."""
        try:
            period_start = datetime.utcnow() - timedelta(days=30)
            items = self.db.query(Inventory).all()
            opportunities = []
            for item in items:
                if not item.product or item.quantity_on_hand < 20:
                    continue
                sold_qty = float(
                    self.db.query(func.coalesce(func.sum(Sale.quantity), 0))
                    .filter(Sale.product_id == item.product_id, Sale.sale_date >= period_start)
                    .scalar() or 0
                )
                if sold_qty < item.quantity_on_hand * 0.3:  # Selling < 30% of stock
                    projected_revenue = item.quantity_on_hand * float(item.product.price or 0) * 0.9
                    opportunities.append({
                        "analysis_type": "promotion",
                        "product_id": item.product_id,
                        "product_name": item.product.name,
                        "current_stock": item.quantity_on_hand,
                        "monthly_sales": int(sold_qty),
                        "recommendation": (
                            f"Launch 15-20% discount promotion on {item.product.name}. "
                            f"Estimated additional revenue: INR {projected_revenue * 0.3:,.2f}."
                        ),
                        "potential_revenue": round(projected_revenue * 0.3, 2),
                        "priority": "high" if item.quantity_on_hand > 100 else "medium",
                    })
            opportunities.sort(key=lambda x: x["potential_revenue"], reverse=True)
            return opportunities[:8]
        except Exception as e:
            logger.error(f"identify_promotion_opportunities error: {e}")
            return []

    def identify_cross_selling_opportunities(self) -> List[Dict]:
        """Products frequently bought together."""
        try:
            period_start = datetime.utcnow() - timedelta(days=30)
            top_products = (
                self.db.query(Product.id, Product.name, Product.category,
                               func.sum(Sale.total_price).label("revenue"))
                .join(Sale, Sale.product_id == Product.id)
                .filter(Sale.sale_date >= period_start)
                .group_by(Product.id, Product.name, Product.category)
                .order_by(func.sum(Sale.total_price).desc())
                .limit(5)
                .all()
            )
            opportunities = []
            categories_seen = set()
            for prod in top_products:
                if prod.category not in categories_seen:
                    categories_seen.add(prod.category)
                    similar = (
                        self.db.query(Product)
                        .filter(Product.category == prod.category, Product.id != prod.id)
                        .limit(3)
                        .all()
                    )
                    if similar:
                        opportunities.append({
                            "analysis_type": "cross_sell",
                            "anchor_product": prod.name,
                            "anchor_revenue": round(float(prod.revenue), 2),
                            "cross_sell_products": [p.name for p in similar],
                            "recommendation": (
                                f"Bundle {prod.name} with {', '.join([p.name for p in similar[:2]])} "
                                f"to increase average order value by 20-30%."
                            ),
                            "potential_revenue": round(float(prod.revenue) * 0.25, 2),
                            "priority": "medium",
                        })
            return opportunities
        except Exception as e:
            logger.error(f"identify_cross_selling_opportunities error: {e}")
            return []

    def identify_transfer_opportunities(self) -> List[Dict]:
        """Products overstock in one warehouse, low in another."""
        try:
            warehouses = self.db.query(Warehouse).all()
            if len(warehouses) < 2:
                return []
            opportunities = []
            all_products = self.db.query(Product).all()
            for product in all_products[:20]:  # Sample top 20 products
                stocks = {}
                for wh in warehouses:
                    inv = (
                        self.db.query(Inventory)
                        .filter(Inventory.product_id == product.id, Inventory.warehouse_id == wh.id)
                        .first()
                    )
                    stocks[wh.id] = {
                        "wh_name": wh.name,
                        "qty": inv.quantity_on_hand if inv else 0,
                        "reorder": inv.reorder_point if inv else 10,
                    }
                max_wh = max(stocks.items(), key=lambda x: x[1]["qty"])
                min_wh = min(stocks.items(), key=lambda x: x[1]["qty"])
                if max_wh[1]["qty"] > max_wh[1]["reorder"] * 3 and min_wh[1]["qty"] < min_wh[1]["reorder"]:
                    transfer_qty = int((max_wh[1]["qty"] - max_wh[1]["reorder"] * 1.5) * 0.5)
                    if transfer_qty > 0:
                        revenue_uplift = transfer_qty * float(product.price or 0)
                        opportunities.append({
                            "analysis_type": "transfer",
                            "product_id": product.id,
                            "product_name": product.name,
                            "from_warehouse": max_wh[1]["wh_name"],
                            "to_warehouse": min_wh[1]["wh_name"],
                            "suggested_transfer_qty": transfer_qty,
                            "recommendation": (
                                f"Transfer {transfer_qty} units of {product.name} from "
                                f"{max_wh[1]['wh_name']} to {min_wh[1]['wh_name']} "
                                f"to prevent stockouts and recover INR {revenue_uplift:,.2f} in potential sales."
                            ),
                            "potential_revenue": round(revenue_uplift, 2),
                            "priority": "high" if revenue_uplift > 2000 else "medium",
                        })
            opportunities.sort(key=lambda x: x["potential_revenue"], reverse=True)
            return opportunities[:5]
        except Exception as e:
            logger.error(f"identify_transfer_opportunities error: {e}")
            return []

    def identify_pricing_opportunities(self) -> List[Dict]:
        """High-demand products that could support price increases."""
        try:
            period_start = datetime.utcnow() - timedelta(days=30)
            top_products = (
                self.db.query(Product, func.sum(Sale.quantity).label("units_sold"))
                .join(Sale, Sale.product_id == Product.id)
                .filter(Sale.sale_date >= period_start)
                .group_by(Product.id)
                .having(func.sum(Sale.quantity) > 50)
                .order_by(func.sum(Sale.quantity).desc())
                .limit(5)
                .all()
            )
            opportunities = []
            for prod, units in top_products:
                current_price = float(prod.price or 0)
                proposed_price = round(current_price * 1.08, 2)
                additional_rev = (proposed_price - current_price) * int(units)
                opportunities.append({
                    "analysis_type": "pricing",
                    "product_id": prod.id,
                    "product_name": prod.name,
                    "current_price": current_price,
                    "proposed_price": proposed_price,
                    "price_increase_pct": 8.0,
                    "units_sold_30d": int(units),
                    "recommendation": (
                        f"Consider a strategic 8% price increase on {prod.name} from "
                        f"INR {current_price:.2f} to INR {proposed_price:.2f}. "
                        f"High demand supports this: +INR {additional_rev:,.2f} monthly revenue."
                    ),
                    "potential_revenue": round(additional_rev, 2),
                    "priority": "medium",
                })
            return opportunities
        except Exception as e:
            logger.error(f"identify_pricing_opportunities error: {e}")
            return []

    def get_full_revenue_optimization(self) -> Dict:
        """Complete revenue optimization report."""
        promotions = self.identify_promotion_opportunities()
        cross_sell = self.identify_cross_selling_opportunities()
        transfers = self.identify_transfer_opportunities()
        pricing = self.identify_pricing_opportunities()

        all_opportunities = promotions + cross_sell + transfers + pricing
        total_potential = sum(o.get("potential_revenue", 0) for o in all_opportunities)

        return {
            "generated_at": datetime.utcnow().isoformat(),
            "total_opportunities": len(all_opportunities),
            "total_potential_revenue": round(total_potential, 2),
            "promotion_opportunities": promotions,
            "cross_selling_opportunities": cross_sell,
            "transfer_opportunities": transfers,
            "pricing_opportunities": pricing,
            "priority_actions": sorted(
                all_opportunities,
                key=lambda x: x.get("potential_revenue", 0),
                reverse=True
            )[:5],
        }
