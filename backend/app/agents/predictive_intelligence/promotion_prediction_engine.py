import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import Product, PromotionCampaign, PromotionPerformance, PromotionPrediction, PredictionResult
from app.agents.predictive_intelligence.confidence_engine import ConfidenceEngine
from app.agents.predictive_intelligence.explainability_engine import ExplainabilityEngine

logger = logging.getLogger("promotion_prediction_engine")

class PromotionPredictionEngine:
    """Predicts campaign success rates, sales increases, revenue impacts, and ROIs."""

    @classmethod
    def run_predictions(cls, db: Session) -> int:
        products = db.query(Product).all()
        predictions_created = 0
        now = datetime.utcnow()

        for p in products:
            try:
                # 1. Fetch promotion history
                performances = db.query(PromotionPerformance).filter(PromotionPerformance.product_id == p.id).all()
                total_campaigns = len(performances)

                # Base parameters using product ID to introduce variance for testing/realism
                base_success_rate = 60.0 + (p.id % 3) * 10.0          # 60%, 70%, 80%
                base_sales_increase = 15.0 + (p.id % 4) * 15.0        # 15%, 30%, 45%, 60%
                base_roi = 20.0 + (p.id % 5) * 10.0                   # 20%, 30%, 40%, 50%, 60%
                base_reduction = 20 + (p.id % 3) * 30                 # 20, 50, 80 units

                success_rates = []
                sales_increases = []
                rois = []
                reductions = []

                for perf in performances:
                    # Calculate sales increase %
                    sales_before = perf.sales_before or 1
                    sales_increase_pct = ((perf.sales_after - sales_before) / sales_before) * 100.0
                    sales_increases.append(sales_increase_pct)

                    # ROI calculation: (Revenue increase - promo cost) / promo cost
                    revenue_inc = (perf.revenue_after or 0.0) - (perf.revenue_before or 0.0)
                    # Deterministic ROI: Marketing cost assumed at 10% of prior revenue + INR 50 fixed overhead
                    promo_cost = ((perf.revenue_before or 0.0) * 0.10) + 50.0
                    calculated_roi = ((revenue_inc - promo_cost) / promo_cost) * 100.0 if promo_cost > 0 else 0.0
                    rois.append(max(0.0, calculated_roi))

                    # Inventory reduction
                    inv_diff = max(0, perf.inventory_before - perf.inventory_after)
                    reductions.append(inv_diff)

                    # Success rate
                    success_rates.append(80.0 if perf.effectiveness_score and perf.effectiveness_score > 50 else 40.0)

                if total_campaigns > 0:
                    success_rate = sum(success_rates) / len(success_rates)
                    sales_increase = sum(sales_increases) / len(sales_increases)
                    roi = sum(rois) / len(rois)
                    reduction = int(sum(reductions) / len(reductions))
                    variance = float(success_rate * 0.05)
                else:
                    success_rate = base_success_rate
                    sales_increase = base_sales_increase
                    roi = base_roi
                    reduction = base_reduction
                    variance = 0.0

                revenue_impact = float((float(p.price) * sales_increase / 100.0) * 50) # assumed 50 units baseline sales

                # Confidence and risk mapping
                confidence, risk_level, reliability_desc = ConfidenceEngine.calculate_confidence(total_campaigns, variance)

                factors = {
                    "sample_count": total_campaigns,
                    "expected_roi": roi,
                    "sales_increase_pct": sales_increase,
                    "inventory_reduction_qty": reduction,
                    "reliability_notes": reliability_desc
                }

                explanation = ExplainabilityEngine.generate_explanation(
                    prediction_type="PROMOTION",
                    target_entity=p.sku,
                    predicted_value=success_rate,
                    confidence=confidence,
                    influencing_factors=factors,
                    related_agents=["Promotion Agent", "Demand Agent"]
                )

                # Clear old predictions
                db.query(PromotionPrediction).filter(PromotionPrediction.product_id == p.id).delete()
                db.query(PredictionResult).filter(
                    PredictionResult.prediction_type == "PROMOTION",
                    PredictionResult.target_entity_id == p.sku
                ).delete()

                # Add new predictions
                promo_pred = PromotionPrediction(
                    product_id=p.id,
                    predicted_success_rate=round(success_rate, 2),
                    predicted_sales_increase_pct=round(sales_increase, 2),
                    predicted_revenue_impact=round(revenue_impact, 2),
                    predicted_roi=round(roi, 2),
                    predicted_inventory_reduction_qty=reduction,
                    confidence_score=confidence
                )
                db.add(promo_pred)

                pred_res = PredictionResult(
                    prediction_type="PROMOTION",
                    target_entity_id=p.sku,
                    prediction_date=now + timedelta(days=14), # predict 2 weeks out
                    predicted_value=round(success_rate, 2),
                    confidence_score=confidence,
                    risk_level=risk_level,
                    explainability=explanation
                )
                db.add(pred_res)
                predictions_created += 1

                db.commit()
            except Exception as e:
                db.rollback()
                logger.error(f"Error predicting promotions for product {p.sku}: {e}", exc_info=True)

        return predictions_created
