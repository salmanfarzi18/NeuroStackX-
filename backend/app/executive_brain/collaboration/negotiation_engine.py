import uuid
from typing import List, Dict, Any
from app.core.database import SessionLocal
from app.models.eb_models import EBNegotiation

class NegotiationEngine:
    """Manages negotiation threads between agents with competing objectives."""

    @staticmethod
    def start_negotiation(topic: str, participants: List[str]) -> str:
        negotiation_id = str(uuid.uuid4())
        db = SessionLocal()
        try:
            negotiation = EBNegotiation(
                negotiation_id=negotiation_id,
                topic=topic,
                participants_json=str(participants),
                status="ACTIVE"
            )
            db.add(negotiation)
            db.commit()
            return negotiation_id
        finally:
            db.close()

    @staticmethod
    def add_proposal(negotiation_id: str, sender: str, proposal: Dict[str, Any]):
        db = SessionLocal()
        try:
            negotiation = db.query(EBNegotiation).filter_by(negotiation_id=negotiation_id).first()
            if negotiation:
                import ast
                history = ast.literal_eval(negotiation.history_json)
                history.append({
                    "sender": sender,
                    "proposal": proposal
                })
                negotiation.history_json = str(history)
                db.commit()
        finally:
            db.close()

    @staticmethod
    def resolve(negotiation_id: str, resolution: Dict[str, Any]):
        db = SessionLocal()
        try:
            negotiation = db.query(EBNegotiation).filter_by(negotiation_id=negotiation_id).first()
            if negotiation:
                negotiation.status = "RESOLVED"
                negotiation.resolution_json = str(resolution)
                db.commit()
        finally:
            db.close()

negotiation_engine = NegotiationEngine()
