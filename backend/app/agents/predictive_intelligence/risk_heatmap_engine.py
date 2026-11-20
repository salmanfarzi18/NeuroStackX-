import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models.models import PredictionResult

logger = logging.getLogger("risk_heatmap_engine")

class RiskHeatmapEngine:
    """Aggregates and formats risks into a heatmap matrix for the frontend dashboard."""

    @classmethod
    def get_risk_heatmap(cls, db: Session) -> List[Dict[str, Any]]:
        try:
            # Query prediction results
            preds = db.query(PredictionResult).order_by(PredictionResult.created_at.desc()).all()
            
            # Filter to get the latest prediction per type and target_entity_id
            latest_preds = {}
            for p in preds:
                key = (p.prediction_type, p.target_entity_id)
                if key not in latest_preds:
                    latest_preds[key] = p

            heatmap = []
            for (p_type, entity_id), p in latest_preds.items():
                heatmap.append({
                    "id": p.id,
                    "prediction_type": p_type,
                    "target_entity_id": entity_id,
                    "predicted_value": p.predicted_value,
                    "confidence_score": p.confidence_score,
                    "risk_level": p.risk_level,
                    "prediction_date": p.prediction_date.isoformat() if p.prediction_date else None,
                    "explainability": p.explainability
                })

            return heatmap
        except Exception as e:
            logger.error(f"Error compiling risk heatmap: {e}", exc_info=True)
            return []
