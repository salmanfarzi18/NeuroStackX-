import logging
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import models
from app.core.enterprise.services import (
    TimelineService, NotificationService, AgentPerformanceService,
    SystemHealthService, AuditService, SearchService, ExplainabilityService,
    DataQualityService, ReadinessService, ActivityFeedService,
    KnowledgeGraphService, ObservabilityService
)

logger = logging.getLogger("enterprise_router")

router = APIRouter(prefix="/api/enterprise", tags=["Enterprise Operating System Integration"])

@router.get("/dashboard")
def get_enterprise_dashboard(db: Session = Depends(get_db)):
    """Unified API compiling summary widgets for the entire enterprise operating system."""
    try:
        health_stat = SystemHealthService.get_system_health(db)
        readiness_stat = ReadinessService.get_readiness(db)
        
        unread_notifications = db.query(models.EnterpriseNotification).filter(
            models.EnterpriseNotification.status == "Unread"
        ).count()
        
        timeline_events_count = db.query(models.EnterpriseTimeline).count()
        shared_memory_count = db.query(models.SharedMemory).count()
        search_index_metrics = db.query(models.EnterpriseSearchIndex).count()

        return {
            "health_score": health_stat.overall_health_score,
            "readiness_score": readiness_stat.overall_score,
            "unread_notifications": unread_notifications,
            "timeline_events_count": timeline_events_count,
            "shared_memory_count": shared_memory_count,
            "search_index_metrics": search_index_metrics,
            "system_status": {
                "cpu": health_stat.cpu_utilization,
                "memory": health_stat.memory_utilization,
                "disk": health_stat.disk_utilization,
                "database": health_stat.database_status,
                "websocket": health_stat.websocket_status,
                "scheduler": health_stat.scheduler_status
            }
        }
    except Exception as e:
        logger.error(f"Error compiling enterprise dashboard: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
def get_enterprise_health(db: Session = Depends(get_db)):
    """Fetches real-time host resource statistics and active database latency checks."""
    try:
        health = SystemHealthService.get_system_health(db)
        observability = ObservabilityService.get_observability_data(db)
        
        return {
            "overall_health_score": health.overall_health_score,
            "cpu_utilization": health.cpu_utilization,
            "memory_utilization": health.memory_utilization,
            "disk_utilization": health.disk_utilization,
            "database_status": health.database_status,
            "api_response_time_ms": health.api_response_time_ms,
            "websocket_status": health.websocket_status,
            "scheduler_status": health.scheduler_status,
            "observability": observability
        }
    except Exception as e:
        logger.error(f"Error fetching system health: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/timeline")
def get_enterprise_timeline(
    search: Optional[str] = None,
    priority: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Fetches chronological supply chain timeline events across all platform agents."""
    try:
        events = TimelineService.get_timeline(db, limit=limit, search=search, priority=priority)
        return [
            {
                "id": ev.id,
                "timestamp": ev.timestamp.isoformat() if ev.timestamp else None,
                "source_agent": ev.source_agent,
                "target_agent": ev.target_agent,
                "event": ev.event,
                "priority": ev.priority,
                "status": ev.status,
                "product_id": ev.product_id,
                "workflow_id": ev.workflow_id
            }
            for ev in events
        ]
    except Exception as e:
        logger.error(f"Error fetching timeline: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/search")
def search_enterprise(query: str, db: Session = Depends(get_db)):
    """Search unified database elements, batch configurations, and logged decisions."""
    try:
        return SearchService.search(db, query)
    except Exception as e:
        logger.error(f"Error in search: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/notifications")
def get_enterprise_notifications(
    status: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Lists alerts, warning flags, and informational notices from all systems."""
    try:
        return NotificationService.get_notifications(db, status=status, limit=limit)
    except Exception as e:
        logger.error(f"Error listing notifications: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/notifications/{notif_id}/status")
def update_notification_status(
    notif_id: int,
    status: str,
    db: Session = Depends(get_db)
):
    """Updates notification status (e.g. Read, Pinned, Resolved, Archived)."""
    try:
        success = NotificationService.update_status(db, notif_id, status)
        if not success:
            raise HTTPException(status_code=404, detail="Notification not found.")
        return {"message": "Notification status updated successfully."}
    except Exception as e:
        logger.error(f"Error updating notification status: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/activity")
def get_enterprise_activity_feed(limit: int = 50, db: Session = Depends(get_db)):
    """Returns single-stream enterprise operational activity feed."""
    try:
        return ActivityFeedService.get_feed(db, limit)
    except Exception as e:
        logger.error(f"Error fetching activity feed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/readiness")
def get_enterprise_readiness(db: Session = Depends(get_db)):
    """Retrieves live code, documentation, and performance compliance readiness score."""
    try:
        return ReadinessService.get_readiness(db)
    except Exception as e:
        logger.error(f"Error fetching platform readiness: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/knowledge-graph")
def get_enterprise_knowledge_graph(db: Session = Depends(get_db)):
    """Compiles logistical node and edge relations between all database elements."""
    try:
        return KnowledgeGraphService.get_graph(db)
    except Exception as e:
        logger.error(f"Error fetching knowledge graph: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/agent-performance")
def get_enterprise_agent_performance(db: Session = Depends(get_db)):
    """Exposes leaderboard statistics and response execution time trends for all agents."""
    try:
        return AgentPerformanceService.get_agent_performance(db)
    except Exception as e:
        logger.error(f"Error fetching agent performance: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/data-quality")
def get_enterprise_data_quality(db: Session = Depends(get_db)):
    """Performs integrity sweeps evaluating missing supplier keys or invalid batches."""
    try:
        return DataQualityService.run_check(db)
    except Exception as e:
        logger.error(f"Error checking data quality: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/audit")
def get_enterprise_audit_trail(limit: int = 100, db: Session = Depends(get_db)):
    """Fetches chronological AI decision trace logging for full audit compliance."""
    try:
        return AuditService.get_audit_trail(db, limit)
    except Exception as e:
        logger.error(f"Error fetching audit trail: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/rebuild-index")
def trigger_enterprise_rebuild(db: Session = Depends(get_db)):
    """Manually forces search indexes and knowledge graph relationships to rebuild."""
    try:
        search_count = SearchService.rebuild_index(db)
        KnowledgeGraphService.rebuild_graph(db)
        return {
            "message": "Index and knowledge graph successfully rebuilt.",
            "items_indexed": search_count
        }
    except Exception as e:
        logger.error(f"Error rebuilding search index: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
