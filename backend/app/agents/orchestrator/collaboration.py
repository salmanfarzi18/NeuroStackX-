import json
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import AgentCollaborationLog

def log_collaboration(db: Session, source_agent: str, target_agent: str, product_id: int, shared_data: dict, reason: str):
    """Logs a collaboration trace between two agents in the database."""
    try:
        log_entry = AgentCollaborationLog(
            product_id=product_id,
            source_agent=source_agent,
            target_agent=target_agent,
            shared_data=json.dumps(shared_data),
            collaboration_reason=reason,
            timestamp=datetime.utcnow()
        )
        db.add(log_entry)
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Failed to write collaboration log: {e}")
