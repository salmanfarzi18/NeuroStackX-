import uuid
from typing import Dict, Any
from app.core.database import SessionLocal
from app.models.eb_models import EBRiskAssessment

class DecisionRiskEngine:
    """Auto-classifies execution risks to trigger appropriate approval chain depths."""

    @staticmethod
    def assess_risk(goal_id: str, factors: Dict[str, float]) -> str:
        # Dummy risk scoring logic
        score = sum(factors.values())
        risk_level = "LOW"
        if score > 80:
            risk_level = "CRITICAL"
        elif score > 50:
            risk_level = "HIGH"
        elif score > 20:
            risk_level = "MEDIUM"

        assessment_id = str(uuid.uuid4())
        db = SessionLocal()
        try:
            assessment = EBRiskAssessment(
                assessment_id=assessment_id,
                goal_id=goal_id,
                risk_level=risk_level,
                factors_json=str(factors),
                score=score
            )
            db.add(assessment)
            db.commit()
            return risk_level
        finally:
            db.close()

decision_risk_engine = DecisionRiskEngine()
