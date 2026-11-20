import json
import logging
from sqlalchemy.orm import Session
from app.models.models import SharedMemory

logger = logging.getLogger("shared_memory_service")

class SharedMemoryService:
    """Manages the centralized read/write intelligence store (shared memory) for all AI agents."""

    @classmethod
    def write_decision(
        cls,
        db: Session,
        agent_name: str,
        decision: str,
        reason: str,
        confidence: float = 100.0,
        context_dict: dict = None,
        product_id: int = None,
        workflow_id: str = None,
        result: str = "Pending"
    ) -> SharedMemory:
        try:
            context_json = json.dumps(context_dict) if context_dict else None
            
            memory_log = SharedMemory(
                agent_name=agent_name,
                decision=decision,
                reason=reason,
                confidence=confidence,
                context=context_json,
                product_id=product_id,
                workflow_id=workflow_id,
                result=result
            )
            db.add(memory_log)
            db.commit()
            db.refresh(memory_log)
            return memory_log
        except Exception as e:
            db.rollback()
            logger.error(f"Error writing to shared memory: {e}", exc_info=True)
            raise e

    @classmethod
    def get_decisions(
        cls,
        db: Session,
        agent_name: str = None,
        product_id: int = None,
        limit: int = 100
    ):
        query = db.query(SharedMemory)
        if agent_name:
            query = query.filter(SharedMemory.agent_name == agent_name)
        if product_id:
            query = query.filter(SharedMemory.product_id == product_id)
        return query.order_by(SharedMemory.created_at.desc()).limit(limit).all()

    @classmethod
    def update_result(cls, db: Session, memory_id: int, result: str) -> bool:
        try:
            log = db.query(SharedMemory).filter(SharedMemory.id == memory_id).first()
            if log:
                log.result = result
                db.commit()
                return True
            return False
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating shared memory result: {e}", exc_info=True)
            return False
