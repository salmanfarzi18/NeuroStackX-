from app.core.database import SessionLocal
from app.models.eb_models import EBTrustScore

class ReputationEngine:
    """Maintains and updates Live Agent Trust Scores."""

    @staticmethod
    def get_trust_score(agent_name: str) -> float:
        db = SessionLocal()
        try:
            score = db.query(EBTrustScore).filter_by(agent_name=agent_name).first()
            if score:
                return score.trust_score
            return 0.5  # Default baseline for unknown agents
        finally:
            db.close()

    @staticmethod
    def update_trust(agent_name: str, delta: float):
        db = SessionLocal()
        try:
            score = db.query(EBTrustScore).filter_by(agent_name=agent_name).first()
            if not score:
                score = EBTrustScore(agent_name=agent_name, trust_score=0.5)
                db.add(score)
            
            # Constrain between 0 and 1
            new_score = score.trust_score + delta
            score.trust_score = max(0.0, min(1.0, new_score))
            db.commit()
        finally:
            db.close()

reputation_engine = ReputationEngine()
