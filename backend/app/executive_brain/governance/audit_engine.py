import uuid
import hashlib
from typing import Dict, Any
from app.core.database import SessionLocal
from app.models.eb_models import EBAuditLog

class AuditEngine:
    """Maintains immutable cryptographic signatures of decisions."""

    @staticmethod
    def log_event(event_type: str, actor: str, payload: Dict[str, Any]) -> str:
        audit_id = str(uuid.uuid4())
        
        # Create cryptographic signature
        payload_str = str(payload)
        signature = hashlib.sha256(f"{audit_id}:{actor}:{payload_str}".encode()).hexdigest()
        
        db = SessionLocal()
        try:
            audit = EBAuditLog(
                audit_id=audit_id,
                event_type=event_type,
                actor=actor,
                payload_json=payload_str,
                hash_signature=signature
            )
            db.add(audit)
            db.commit()
            return audit_id
        finally:
            db.close()

audit_engine = AuditEngine()
