import uuid
from typing import List
from datetime import datetime
from app.core.database import SessionLocal
from app.models.eb_models import EBConflict

class ConflictResolutionEngine:
    """Detects and resolves conflicts between agent recommendations."""

    @staticmethod
    def detect_conflict(description: str, parties: List[str]) -> str:
        conflict_id = str(uuid.uuid4())
        db = SessionLocal()
        try:
            conflict = EBConflict(
                conflict_id=conflict_id,
                description=description,
                parties_json=str(parties),
                status="DETECTED"
            )
            db.add(conflict)
            db.commit()
            return conflict_id
        finally:
            db.close()

    @staticmethod
    def resolve_conflict(conflict_id: str, resolution_strategy: str):
        db = SessionLocal()
        try:
            conflict = db.query(EBConflict).filter_by(conflict_id=conflict_id).first()
            if conflict:
                conflict.status = "RESOLVED"
                conflict.resolution_strategy = resolution_strategy
                conflict.resolved_at = datetime.utcnow()
                db.commit()
        finally:
            db.close()

conflict_resolution_engine = ConflictResolutionEngine()
