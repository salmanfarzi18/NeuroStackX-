from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.core.shared_memory.memory_service import SharedMemoryService
from app.core.shared_memory.memory_statistics import SharedMemoryStatistics
from app.core.shared_memory.memory_cleanup import SharedMemoryCleanup

router = APIRouter(prefix="/api/shared-memory", tags=["Shared Memory"])

@router.get("/decisions")
def get_decisions(
    agent_name: Optional[str] = None,
    product_id: Optional[int] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    return SharedMemoryService.get_decisions(db, agent_name=agent_name, product_id=product_id, limit=limit)

@router.get("/statistics")
def get_statistics(db: Session = Depends(get_db)):
    return SharedMemoryStatistics.get_summary_statistics(db)

@router.post("/cleanup")
def trigger_cleanup(days: int = 90, db: Session = Depends(get_db)):
    deleted = SharedMemoryCleanup.purge_old_records(db, days_retention=days)
    return {"message": f"Successfully purged {deleted} records from shared memory."}
