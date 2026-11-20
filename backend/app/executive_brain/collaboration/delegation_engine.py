import uuid
from typing import Dict, List, Any
from app.core.database import SessionLocal
from app.models.eb_models import EBDelegation

class DelegationEngine:
    """Handles task delegation, splitting, and tracking between agents."""

    @staticmethod
    def delegate_task(delegator: str, delegatee: str, parent_task_id: str, payload: Dict[str, Any]) -> str:
        delegation_id = str(uuid.uuid4())
        db = SessionLocal()
        try:
            delegation = EBDelegation(
                delegation_id=delegation_id,
                parent_task_id=parent_task_id,
                delegator=delegator,
                delegatee=delegatee,
                payload_json=str(payload),
                status="PENDING"
            )
            db.add(delegation)
            db.commit()
            return delegation_id
        finally:
            db.close()

    @staticmethod
    def update_status(delegation_id: str, status: str, result: Dict[str, Any] = None):
        db = SessionLocal()
        try:
            delegation = db.query(EBDelegation).filter_by(delegation_id=delegation_id).first()
            if delegation:
                delegation.status = status
                if result is not None:
                    delegation.result_json = str(result)
                db.commit()
        finally:
            db.close()

delegation_engine = DelegationEngine()
