from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.models import SharedMemory

class SharedMemoryStatistics:
    """Computes statistical metrics and distribution breakdowns of the shared memory pool."""

    @classmethod
    def get_summary_statistics(cls, db: Session) -> dict:
        total_entries = db.query(SharedMemory).count()
        if total_entries == 0:
            return {
                "total_entries": 0,
                "avg_confidence": 100.0,
                "agent_distribution": {},
                "success_rate": 100.0
            }

        avg_conf = db.query(func.avg(SharedMemory.confidence)).scalar() or 100.0
        success_count = db.query(SharedMemory).filter(SharedMemory.result == "Success").count()
        pending_count = db.query(SharedMemory).filter(SharedMemory.result == "Pending").count()
        failed_count = db.query(SharedMemory).filter(SharedMemory.result == "Failed").count()

        # Success rate of evaluated actions (exclude pending)
        evaluated = success_count + failed_count
        success_rate = (success_count / evaluated * 100.0) if evaluated > 0 else 100.0

        # Distribution by agent
        distribution = {}
        agent_counts = db.query(
            SharedMemory.agent_name, func.count(SharedMemory.id)
        ).group_by(SharedMemory.agent_name).all()
        
        for agent_name, count in agent_counts:
            distribution[agent_name] = count

        return {
            "total_entries": total_entries,
            "avg_confidence": round(float(avg_conf), 2),
            "success_rate": round(success_rate, 2),
            "status_breakdown": {
                "Success": success_count,
                "Pending": pending_count,
                "Failed": failed_count
            },
            "agent_distribution": distribution
        }
