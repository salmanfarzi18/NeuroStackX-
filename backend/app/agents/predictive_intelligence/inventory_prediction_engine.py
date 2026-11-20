import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import Product, Sale, Inventory, InventoryPrediction, PredictionResult
from app.agents.predictive_intelligence.confidence_engine import ConfidenceEngine
from app.agents.predictive_intelligence.explainability_engine import ExplainabilityEngine

logger = logging.getLogger("inventory_prediction_engine")

class InventoryPredictionEngine:
    """Predicts future inventory stockouts, safety stock, and reorder recommendation dates."""

    @classmethod
    def run_predictions(cls, db: Session) -> int:
        products = db.query(Product).all()
        predictions_created = 0
        now = datetime.utcnow()

        for p in products:
            try:
                # 1. Fetch inventory and sales history
                inv = db.query(Inventory).filter(Inventory.product_id == p.id).first()
                if not inv:
                    continue

                sales = db.query(Sale).filter(Sale.product_id == p.id).order_by(Sale.sale_date.asc()).all()
                qty_on_hand = inv.quantity_on_hand
                reorder_point = inv.reorder_point

                # Calculate sales velocity (daily average)
                sales_count = len(sales)
                if sales_count > 0:
                    total_sales_qty = sum(s.quantity for s in sales)
                    # Use time span of sales or simple count
                    first_sale_date = sales[0].sale_date
                    last_sale_date = sales[-1].sale_date
                    days_span = max(1, (last_sale_date - first_sale_date).days)
                    # Calculate sales velocity (units/day)
                    sales_velocity = total_sales_qty / days_span
                    # Calculate variance for confidence scoring
                    variance = max(0.0, float(sales_velocity * 0.1))
                else:
                    sales_velocity = 1.0  # default velocity if no sales
                    variance = 0.0

                # 2. Predict stockout and reorder dates
                if sales_velocity > 0:
                    days_to_stockout = qty_on_hand / sales_velocity
                    predicted_stockout_date = now + timedelta(days=days_to_stockout)
                    
                    if qty_on_hand > reorder_point:
                        days_to_reorder = (qty_on_hand - reorder_point) / sales_velocity
                        predicted_reorder_date = now + timedelta(days=days_to_reorder)
                    else:
                        predicted_reorder_date = now
                else:
                    predicted_stockout_date = now + timedelta(days=365)
                    predicted_reorder_date = now + timedelta(days=365)

                # Recommended safety stock and order quantity
                # Heuristics based on sales velocity and lead time (assume 5-day lead time)
                lead_time_days = 5.0
                recommended_safety_stock = max(10, int(sales_velocity * lead_time_days * 1.5))
                recommended_order_qty = max(50, int(sales_velocity * 30))  # 30 days of supply
                future_inventory_qty = max(0, int(qty_on_hand - sales_velocity * 7)) # Forecasted stock in 7 days
                future_inventory_value = float(future_inventory_qty * float(p.price))

                # Calculate confidence & risk
                confidence, risk, reliability = ConfidenceEngine.calculate_confidence(sales_count, variance)

                # Generate explainability rationale
                factors = {
                    "sample_count": sales_count,
                    "current_stock": qty_on_hand,
                    "reorder_point": reorder_point,
                    "sales_velocity": sales_velocity,
                    "stockout_date": predicted_stockout_date.strftime("%Y-%m-%d %H:%M:%S"),
                    "reorder_date": predicted_reorder_date.strftime("%Y-%m-%d %H:%M:%S")
                }

                explanation = ExplainabilityEngine.generate_explanation(
                    prediction_type="INVENTORY",
                    target_entity=p.sku,
                    predicted_value=float(qty_on_hand),
                    confidence=confidence,
                    influencing_factors=factors,
                    related_agents=["Inventory Agent", "Demand Agent"]
                )

                # Clear old predictions
                db.query(InventoryPrediction).filter(InventoryPrediction.product_id == p.id).delete()
                db.query(PredictionResult).filter(
                    PredictionResult.prediction_type == "INVENTORY",
                    PredictionResult.target_entity_id == p.sku
                ).delete()

                # Add new predictions
                inv_pred = InventoryPrediction(
                    product_id=p.id,
                    predicted_stockout_date=predicted_stockout_date,
                    predicted_reorder_date=predicted_reorder_date,
                    future_inventory_qty=future_inventory_qty,
                    future_inventory_value=future_inventory_value,
                    recommended_order_qty=recommended_order_qty,
                    recommended_safety_stock=recommended_safety_stock
                )
                db.add(inv_pred)

                pred_res = PredictionResult(
                    prediction_type="INVENTORY",
                    target_entity_id=p.sku,
                    prediction_date=predicted_stockout_date,
                    predicted_value=float(qty_on_hand),
                    confidence_score=confidence,
                    risk_level=risk,
                    explainability=explanation
                )
                db.add(pred_res)
                predictions_created += 1

                db.commit()
            except Exception as e:
                db.rollback()
                logger.error(f"Error predicting inventory for product {p.sku}: {e}", exc_info=True)

        return predictions_created
