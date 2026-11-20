import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import Product, ProductBatch, ExpiryPrediction, PredictionResult, Sale
from app.agents.predictive_intelligence.confidence_engine import ConfidenceEngine
from app.agents.predictive_intelligence.explainability_engine import ExplainabilityEngine

logger = logging.getLogger("expiry_prediction_engine")

class ExpiryPredictionEngine:
    """Predicts product batch expiration waste levels, probabilities, and clearance discount recommendations."""

    @classmethod
    def run_predictions(cls, db: Session) -> int:
        products = db.query(Product).all()
        predictions_created = 0
        now = datetime.utcnow()

        for p in products:
            try:
                # 1. Fetch active batches for this product
                batches = db.query(ProductBatch).filter(
                    ProductBatch.product_id == p.id,
                    ProductBatch.remaining_quantity > 0,
                    ProductBatch.expiry_date > now
                ).all()

                if not batches:
                    continue

                # Get sales velocity to estimate usage
                sales = db.query(Sale).filter(Sale.product_id == p.id).all()
                if sales:
                    total_sales = sum(s.quantity for s in sales)
                    first_sale = sales[0].sale_date
                    last_sale = sales[-1].sale_date
                    days = max(1, (last_sale - first_sale).days)
                    sales_velocity = total_sales / days
                else:
                    sales_velocity = 1.0  # fallback

                total_expired_qty = 0
                total_expired_value = 0.0
                max_waste_prob = 0.0
                earliest_clearance_date = None
                discount_pct = 0.0

                for b in batches:
                    days_remaining = max(1, (b.expiry_date - now).days)
                    projected_sales = sales_velocity * days_remaining
                    expired_qty = max(0, b.remaining_quantity - int(projected_sales))
                    expired_value = expired_qty * float(p.price)
                    
                    waste_prob = (expired_qty / b.remaining_quantity) * 100.0 if b.remaining_quantity > 0 else 0.0

                    total_expired_qty += expired_qty
                    total_expired_value += expired_value
                    if waste_prob > max_waste_prob:
                        max_waste_prob = waste_prob

                    # Clearance recommendation: 30 days before expiry, or halfway if less than 60 days
                    days_before = min(30, int(days_remaining / 2))
                    clearance_date = b.expiry_date - timedelta(days=days_before)
                    if earliest_clearance_date is None or clearance_date < earliest_clearance_date:
                        earliest_clearance_date = clearance_date

                if max_waste_prob > 80.0:
                    discount_pct = 50.0
                elif max_waste_prob > 50.0:
                    discount_pct = 30.0
                elif max_waste_prob > 20.0:
                    discount_pct = 15.0
                else:
                    discount_pct = 0.0

                # Confidence and risk mapping
                confidence, risk_level, reliability_desc = ConfidenceEngine.calculate_confidence(len(batches), max_waste_prob * 0.1)

                factors = {
                    "active_batches_count": len(batches),
                    "sales_velocity": sales_velocity,
                    "max_waste_probability_pct": max_waste_prob,
                    "expiry_date": (batches[0].expiry_date.strftime("%Y-%m-%d") if batches else "N/A")
                }

                explanation = ExplainabilityEngine.generate_explanation(
                    prediction_type="EXPIRY",
                    target_entity=p.sku,
                    predicted_value=float(total_expired_qty),
                    confidence=confidence,
                    influencing_factors=factors,
                    related_agents=["Expiry Agent", "Inventory Agent"]
                )

                # Clear old predictions
                db.query(ExpiryPrediction).filter(ExpiryPrediction.product_id == p.id).delete()
                db.query(PredictionResult).filter(
                    PredictionResult.prediction_type == "EXPIRY",
                    PredictionResult.target_entity_id == p.sku
                ).delete()

                # Add new predictions
                exp_pred = ExpiryPrediction(
                    product_id=p.id,
                    predicted_expired_qty=total_expired_qty,
                    predicted_expired_value=round(total_expired_value, 2),
                    waste_probability=round(max_waste_prob, 2),
                    recommended_clearance_date=earliest_clearance_date,
                    recommended_discount_pct=discount_pct
                )
                db.add(exp_pred)

                pred_res = PredictionResult(
                    prediction_type="EXPIRY",
                    target_entity_id=p.sku,
                    prediction_date=earliest_clearance_date or (now + timedelta(days=30)),
                    predicted_value=float(total_expired_qty),
                    confidence_score=confidence,
                    risk_level=risk_level,
                    explainability=explanation
                )
                db.add(pred_res)
                predictions_created += 1

                db.commit()
            except Exception as e:
                db.rollback()
                logger.error(f"Error predicting expiry for product {p.sku}: {e}", exc_info=True)

        return predictions_created
