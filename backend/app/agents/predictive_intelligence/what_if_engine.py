import logging
import json
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import Product, Sale, Inventory, ProductBatch, WhatIfScenario
from app.agents.predictive_intelligence.schemas import WhatIfRequestSchema

logger = logging.getLogger("what_if_engine")

class WhatIfEngine:
    """Evaluates business and inventory impact of simulated supply chain shocks."""

    @classmethod
    def simulate_scenario(cls, db: Session, request: WhatIfRequestSchema) -> WhatIfScenario:
        products = db.query(Product).all()
        
        # Initialize outputs
        revenue_impact = 0.0
        cash_flow_impact = 0.0
        stockout_products = []
        recommendations_list = []

        # 1. Base calculations: Determine daily sales velocity for products
        for p in products:
            try:
                inv = db.query(Inventory).filter(Inventory.product_id == p.id).first()
                if not inv:
                    continue

                sales = db.query(Sale).filter(Sale.product_id == p.id).all()
                if sales:
                    total_sales = sum(s.quantity for s in sales)
                    first_sale = sales[0].sale_date
                    last_sale = sales[-1].sale_date
                    days = max(1, (last_sale - first_sale).days)
                    sales_velocity = total_sales / days
                else:
                    sales_velocity = 1.0  # fallback velocity

                qty_on_hand = inv.quantity_on_hand
                price = float(p.price)

                # Apply Scenario Shocks
                # A. Demand Shock
                impacted_velocity = sales_velocity * (1.0 + (request.demand_increase_pct / 100.0))
                
                # B. Supplier Delay Shock (shifts lead time)
                delay_days = request.supplier_delay_days or 0
                effective_lead_time = 5.0 + delay_days # assume normal lead time is 5 days
                
                # Calculate new safety stock threshold
                new_safety_stock = impacted_velocity * effective_lead_time

                # Check if stock level is sufficient to prevent stockout under this scenario
                # Projecting 14 days out
                projected_usage = impacted_velocity * 14
                
                # Apply Replenishment Orders
                replenish_qty = 0
                if request.replenishment_orders:
                    for ro in request.replenishment_orders:
                        if ro.get("product_id") == p.id:
                            replenish_qty += ro.get("quantity", 0)
                
                effective_qty = qty_on_hand + replenish_qty

                if effective_qty < projected_usage:
                    # Stockout predicted
                    deficit = projected_usage - effective_qty
                    lost_sales_revenue = deficit * price
                    revenue_impact -= lost_sales_revenue
                    cash_flow_impact -= lost_sales_revenue * 0.9  # 90% cash flow impact of revenue
                    
                    days_remaining = qty_on_hand / impacted_velocity if impacted_velocity > 0 else 0
                    stockout_products.append({
                        "product_id": p.id,
                        "sku": p.sku,
                        "product_name": p.name,
                        "current_stock": qty_on_hand,
                        "projected_deficit": int(deficit),
                        "days_to_stockout": round(days_remaining, 1),
                        "estimated_lost_revenue": round(lost_sales_revenue, 2)
                    })

                elif request.demand_increase_pct > 0:
                    # Positive demand bump if we have inventory
                    extra_sold = (impacted_velocity - sales_velocity) * 14
                    extra_sold = min(extra_sold, qty_on_hand - projected_usage) # capped by availability
                    if extra_sold > 0:
                        extra_rev = extra_sold * price
                        revenue_impact += extra_rev
                        cash_flow_impact += extra_rev * 0.9

            except Exception as e:
                logger.error(f"Error simulating product {p.sku}: {e}")

        # C. Temperature increase (affects perishable batches)
        if request.temperature_increase_c and request.temperature_increase_c > 0.0:
            # Fetch batches expiring in next 60 days
            now = datetime.utcnow()
            target_date = now + timedelta(days=60)
            batches = db.query(ProductBatch).filter(
                ProductBatch.remaining_quantity > 0,
                ProductBatch.expiry_date <= target_date
            ).all()

            for b in batches:
                # Temperature acceleration increases waste probability by 5% per degree Celsius
                temp_factor = request.temperature_increase_c * 0.05
                waste_qty = min(b.remaining_quantity, int(b.remaining_quantity * temp_factor))
                product = db.query(Product).filter(Product.id == b.product_id).first()
                if product:
                    waste_cost = waste_qty * float(product.price)
                    revenue_impact -= waste_cost
                    cash_flow_impact -= waste_cost

            recommendations_list.append(
                f"Temperature breach of +{request.temperature_increase_c}C detected. "
                "Expedite cold-chain items or apply discount clearance immediately to clear high-risk batches."
            )

        # D. Capacity reduction shock
        if request.capacity_reduction_pct and request.capacity_reduction_pct > 0.0:
            recommendations_list.append(
                f"Simulated {request.capacity_reduction_pct}% rack capacity loss. "
                "Halt incoming non-essential purchase orders and reroute fast-moving items to secondary zone."
            )

        # E. Promotion cancellation shock
        if request.promotion_cancelled:
            promo_loss = 2500.0  # assumed loss if promotions are cancelled
            revenue_impact -= promo_loss
            cash_flow_impact -= promo_loss
            recommendations_list.append("Promotion cancellation will reduce short term velocity. Reallocate marketing budget to supplier recovery.")

        # F. Relocation moves
        if request.relocation_moves:
            for rm in request.relocation_moves:
                prod_id = rm.get("product_id")
                target_zone = rm.get("target_zone")
                if target_zone == "COLD_STORAGE":
                    recommendations_list.append(f"Relocation of Product {prod_id} to COLD_STORAGE will reduce spoilage risks but increase energy costs.")
                else:
                    recommendations_list.append(f"Relocation of Product {prod_id} to {target_zone} modeled for capacity balancing.")

        # Consolidate recommendations
        if delay_days > 0:
            recommendations_list.append(
                f"With supplier delays of {delay_days} days, procure safety stock from secondary suppliers immediately."
            )
        if request.demand_increase_pct > 0:
            recommendations_list.append(
                f"Demand surge of {request.demand_increase_pct}% will trigger stockouts. Increase reorder triggers by 25%."
            )

        if not recommendations_list:
            recommendations_list.append("Supply chain resilient under baseline simulation scenario.")

        # Create scenario record
        scenario = WhatIfScenario(
            scenario_name=request.scenario_name,
            input_parameters=json.dumps(request.dict()),
            predicted_revenue_impact=round(revenue_impact, 2),
            predicted_cash_flow_impact=round(cash_flow_impact, 2),
            predicted_stockout_risk_products=json.dumps(stockout_products),
            recommendations=" | ".join(recommendations_list)
        )

        db.add(scenario)
        db.commit()
        db.refresh(scenario)
        return scenario
