import uuid
from app.core.database import SessionLocal
from app.models.eb_models import EBEscalation, EBApproval

class EscalationEngine:
    """Elevates pending approvals upon timeout or risk increase."""

    @staticmethod
    def escalate(approval_id: str, reason: str, target_role: str) -> str:
        escalation_id = str(uuid.uuid4())
        db = SessionLocal()
        try:
            escalation = EBEscalation(
                escalation_id=escalation_id,
                approval_id=approval_id,
                reason=reason,
                escalated_to_role=target_role
            )
            db.add(escalation)
            
            approval = db.query(EBApproval).filter_by(approval_id=approval_id).first()
            if approval:
                approval.status = "ESCALATED"
                
            db.commit()
            return escalation_id
        finally:
            db.close()

escalation_engine = EscalationEngine()
