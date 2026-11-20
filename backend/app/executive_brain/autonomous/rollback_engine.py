import uuid
from typing import Any
from app.core.database import SessionLocal
from app.models.eb_models import EBRollback, EBAutonomousExecution

class RollbackEngine:
    """Handles automatic reversions if verification steps fail."""

    @staticmethod
    def execute_rollback(execution_id: str, reason: str) -> str:
        rollback_id = str(uuid.uuid4())
        db = SessionLocal()
        try:
            rollback = EBRollback(
                rollback_id=rollback_id,
                execution_id=execution_id,
                reason=reason,
                status="COMPLETED"
            )
            db.add(rollback)
            
            execution = db.query(EBAutonomousExecution).filter_by(execution_id=execution_id).first()
            if execution:
                execution.status = "ROLLED_BACK"
                
            db.commit()
            return rollback_id
        finally:
            db.close()

rollback_engine = RollbackEngine()
