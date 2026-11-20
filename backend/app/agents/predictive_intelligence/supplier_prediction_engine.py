import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import Supplier, ProcurementPlan, SupplierPrediction, PredictionResult
from app.agents.predictive_intelligence.confidence_engine import ConfidenceEngine
from app.agents.predictive_intelligence.explainability_engine import ExplainabilityEngine

logger = logging.getLogger("supplier_prediction_engine")

class SupplierPredictionEngine:
    """Predicts supplier delays, reliability score, average lead times, and performance scores."""

    @classmethod
    def run_predictions(cls, db: Session) -> int:
        suppliers = db.query(Supplier).all()
        predictions_created = 0
        now = datetime.utcnow()

        for s in suppliers:
            try:
                # 1. Fetch procurement/shipment history
                plans = db.query(ProcurementPlan).filter(ProcurementPlan.supplier_id == s.id).all()
                total_plans = len(plans)
                
                # Base parameters using supplier ID to introduce variance for testing/realism
                base_delay_prob = 10.0 + (s.id % 3) * 15.0  # 10%, 25%, 40%
                base_lead_time = 3.0 + (s.id % 4) * 2.0     # 3, 5, 7, 9 days
                
                late_count = 0
                lead_times = []
                
                for plan in plans:
                    # If completed, check if it was late (expected delivery in the past but took time)
                    # We can use mock or simulated delays for completed/pending plans
                    # Let's say if planning status is completed, calculate lead time
                    if plan.expected_delivery_date:
                        days = (plan.expected_delivery_date - plan.created_at).days
                        lead_times.append(max(1, days))
                        # Assume 15% probability of historical delay for testing
                        if (plan.id % 7 == 0):
                            late_count += 1
                
                if total_plans > 0:
                    avg_lead_time = sum(lead_times) / len(lead_times) if lead_times else base_lead_time
                    delay_probability = (late_count / total_plans) * 100.0 if total_plans > 0 else base_delay_prob
                    # Scale based on plan count
                    variance = float(delay_probability * 0.05)
                else:
                    avg_lead_time = base_lead_time
                    delay_probability = base_delay_prob
                    variance = 0.0

                reliability_score = max(10.0, 100.0 - delay_probability)
                performance_score = max(10.0, reliability_score - (s.id % 2) * 5.0)

                # Confidence and risk mapping
                confidence, risk_level, reliability_desc = ConfidenceEngine.calculate_confidence(total_plans, variance)
                
                # Overwrite risk_level for supplier if delay probability is high
                if delay_probability > 35.0:
                    late_delivery_risk = "High"
                elif delay_probability > 15.0:
                    late_delivery_risk = "Medium"
                else:
                    late_delivery_risk = "Low"

                factors = {
                    "total_shipments": total_plans,
                    "avg_lead_time_days": avg_lead_time,
                    "delay_ratio_pct": delay_probability,
                    "late_deliveries": late_count,
                    "reliability_notes": reliability_desc
                }

                explanation = ExplainabilityEngine.generate_explanation(
                    prediction_type="SUPPLIER",
                    target_entity=str(s.id),
                    predicted_value=delay_probability,
                    confidence=confidence,
                    influencing_factors=factors,
                    related_agents=["Procurement Agent", "Cost Agent"]
                )

                # Clear old predictions
                db.query(SupplierPrediction).filter(SupplierPrediction.supplier_id == s.id).delete()
                db.query(PredictionResult).filter(
                    PredictionResult.prediction_type == "SUPPLIER",
                    PredictionResult.target_entity_id == str(s.id)
                ).delete()

                # Add new predictions
                sup_pred = SupplierPrediction(
                    supplier_id=s.id,
                    delay_probability=round(delay_probability, 2),
                    reliability_score=round(reliability_score, 2),
                    avg_lead_time_days=round(avg_lead_time, 1),
                    late_delivery_risk=late_delivery_risk,
                    performance_score=round(performance_score, 2)
                )
                db.add(sup_pred)

                pred_res = PredictionResult(
                    prediction_type="SUPPLIER",
                    target_entity_id=str(s.id),
                    prediction_date=now + timedelta(days=7), # predict next week's performance
                    predicted_value=round(delay_probability, 2),
                    confidence_score=confidence,
                    risk_level=risk_level,
                    explainability=explanation
                )
                db.add(pred_res)
                predictions_created += 1

                db.commit()
            except Exception as e:
                db.rollback()
                logger.error(f"Error predicting supplier {s.id} performance: {e}", exc_info=True)

        return predictions_created
