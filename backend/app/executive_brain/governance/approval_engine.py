import uuid
from typing import Dict, Any
from datetime import datetime
from app.core.database import SessionLocal
from app.models.eb_models import EBApproval, EBApprovalHistory

class ApprovalEngine:
    """Manages routing and state-management of human approval workflows."""

    @staticmethod
    def create_approval_request(goal_id: str, title: str, description: str, risk_level: str) -> str:
        approval_id = str(uuid.uuid4())
        db = SessionLocal()
        try:
            approval = EBApproval(
                approval_id=approval_id,
                goal_id=goal_id,
                title=title,
                description=description,
                risk_level=risk_level,
                status="PENDING"
            )
            db.add(approval)
            db.commit()
            return approval_id
        finally:
            db.close()

    @staticmethod
    def process_decision(approval_id: str, decision: str, actor: str, notes: str = ""):
        db = SessionLocal()
        try:
            approval = db.query(EBApproval).filter_by(approval_id=approval_id).first()
            if approval:
                approval.status = decision
                approval.updated_at = datetime.utcnow()
                
                history = EBApprovalHistory(
                    approval_id=approval_id,
                    action=decision,
                    actor=actor,
                    notes=notes
                )
                db.add(history)
                db.commit()
        finally:
            db.close()

approval_engine = ApprovalEngine()
