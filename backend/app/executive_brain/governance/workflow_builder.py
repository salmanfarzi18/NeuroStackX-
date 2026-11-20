from typing import List
from app.core.database import SessionLocal
from app.models.eb_models import EBApprovalStep
import uuid

class WorkflowBuilder:
    """Builds multi-level sequential and parallel approval chains."""

    @staticmethod
    def build_workflow(approval_id: str, roles: List[str]) -> bool:
        db = SessionLocal()
        try:
            for i, role in enumerate(roles):
                step = EBApprovalStep(
                    step_id=str(uuid.uuid4()),
                    approval_id=approval_id,
                    role_required=role,
                    step_order=i + 1
                )
                db.add(step)
            db.commit()
            return True
        finally:
            db.close()

workflow_builder = WorkflowBuilder()
