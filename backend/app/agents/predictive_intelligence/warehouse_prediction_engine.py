import logging
import json
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import WarehouseRack, WarehouseZone, ProcurementPlan, WarehousePrediction, PredictionResult
from app.agents.predictive_intelligence.confidence_engine import ConfidenceEngine
from app.agents.predictive_intelligence.explainability_engine import ExplainabilityEngine

logger = logging.getLogger("warehouse_prediction_engine")

class WarehousePredictionEngine:
    """Predicts rack utilization, warehouse capacity percentage, zone congestions, and worker loads."""

    @classmethod
    def run_predictions(cls, db: Session) -> int:
        predictions_created = 0
        now = datetime.utcnow()

        try:
            # 1. Fetch current warehouse racks and zones
            racks = db.query(WarehouseRack).all()
            zones = db.query(WarehouseZone).all()

            total_capacity = sum(r.capacity for r in racks) if racks else 1000
            current_util = sum(r.current_utilization for r in racks) if racks else 600
            current_util_pct = (current_util / total_capacity) * 100.0 if total_capacity > 0 else 60.0

            # 2. Get incoming procurement quantities
            incoming_plans = db.query(ProcurementPlan).filter(
                ProcurementPlan.status.in_(["Pending", "Approved"])
            ).all()
            incoming_units = sum(p.quantity for p in incoming_plans)

            # Predict utilization for 7, 30, and 90 days
            horizons = [7, 30, 90]
            for days in horizons:
                target_date = now + timedelta(days=days)

                # Space needed is based on incoming units and growth factor
                space_needed = max(50, incoming_units + days * 10)
                
                # Predicted utilization increases with incoming stock
                pred_util_pct = min(98.0, current_util_pct + (space_needed / total_capacity * 100.0))
                pred_capacity_pct = pred_util_pct

                # Zone level congestion prediction (JSON string)
                zone_congestion = {}
                for z in zones:
                    # Heuristic: zone is congested if it's FAST_MOVING or has high utilization
                    util_pct = z.utilization_percentage if hasattr(z, "utilization_percentage") else 60.0
                    if z.zone_type == "FAST_MOVING" or util_pct > 80.0:
                        level = "Critical" if days >= 30 else "High"
                    elif util_pct > 60.0:
                        level = "Medium"
                    else:
                        level = "Low"
                    zone_congestion[z.zone_name] = level

                if not zone_congestion:
                    zone_congestion = {
                        "FAST_MOVING": "High",
                        "SLOW_MOVING": "Low",
                        "EXPIRY_ZONE": "Medium",
                        "RECEIVING": "Low"
                    }

                # Predicted worker load multiplier
                worker_load = 1.0 + (space_needed / 500.0)

                future_storage_needs = (
                    f"Warehouse capacity is expected to reach {pred_util_pct:.1f}% in the next {days} days. "
                    f"Recommended to optimize zone allocations and clear slow moving products."
                )

                # Confidence and risk
                data_points = len(racks) + len(zones) + len(incoming_plans)
                variance = abs(pred_util_pct - current_util_pct) / 10.0
                confidence, risk_level, reliability_desc = ConfidenceEngine.calculate_confidence(data_points, variance)

                factors = {
                    "racks_count": len(racks),
                    "zones_count": len(zones),
                    "incoming_units": incoming_units,
                    "current_utilization_pct": current_util_pct,
                    "worker_load_multiplier": worker_load
                }

                explanation = ExplainabilityEngine.generate_explanation(
                    prediction_type="WAREHOUSE",
                    target_entity=f"WAREHOUSE_GLOBAL_{days}D",
                    predicted_value=pred_util_pct,
                    confidence=confidence,
                    influencing_factors=factors,
                    related_agents=["Digital Twin Agent", "Inventory Agent"]
                )

                # Clear old predictions
                target_date_start = datetime(target_date.year, target_date.month, target_date.day, 0, 0, 0)
                target_date_end = datetime(target_date.year, target_date.month, target_date.day, 23, 59, 59)

                db.query(WarehousePrediction).filter(
                    WarehousePrediction.target_date >= target_date_start,
                    WarehousePrediction.target_date <= target_date_end
                ).delete()

                db.query(PredictionResult).filter(
                    PredictionResult.prediction_type == f"WAREHOUSE_{days}D",
                ).delete()

                # Add new predictions
                wh_pred = WarehousePrediction(
                    target_date=target_date,
                    predicted_rack_utilization_pct=round(pred_util_pct, 2),
                    predicted_warehouse_capacity_pct=round(pred_capacity_pct, 2),
                    predicted_zone_congestion=json.dumps(zone_congestion),
                    predicted_space_needed_units=space_needed,
                    predicted_future_storage_needs=future_storage_needs,
                    predicted_worker_load=round(worker_load, 2)
                )
                db.add(wh_pred)

                pred_res = PredictionResult(
                    prediction_type=f"WAREHOUSE_{days}D",
                    target_entity_id="WAREHOUSE_TOTAL",
                    prediction_date=target_date,
                    predicted_value=round(pred_util_pct, 2),
                    confidence_score=confidence,
                    risk_level=risk_level,
                    explainability=explanation
                )
                db.add(pred_res)
                predictions_created += 1

            db.commit()
        except Exception as e:
            db.rollback()
            logger.error(f"Error predicting warehouse metrics: {e}", exc_info=True)

        return predictions_created
