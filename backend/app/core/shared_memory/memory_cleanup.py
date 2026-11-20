import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import SharedMemory

logger = logging.getLogger("shared_memory_cleanup")

class SharedMemoryCleanup:
    """Manages data retention and purging of historical shared memory logs."""

    @classmethod
    def purge_old_records(cls, db: Session, days_retention: int = 90) -> int:
        try:
            cutoff = datetime.utcnow() - timedelta(days=days_retention)
            deleted = db.query(SharedMemory).filter(SharedMemory.created_at < cutoff).delete()
            db.commit()
            logger.info(f"Purged {deleted} historical shared memory records older than {days_retention} days.")
            return deleted
        except Exception as e:
            db.rollback()
            logger.error(f"Error purging old shared memory: {e}", exc_info=True)
            return 0
