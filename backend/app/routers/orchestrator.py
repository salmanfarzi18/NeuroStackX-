from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import models
from app.models.models import AgentCollaborationLog, AgentStatus, Recommendation
from app.agents.orchestrator.service import OrchestratorService
from app.routers.auth import get_current_user, check_role

router = APIRouter(prefix="/api/agents/orchestrator", tags=["Agent Orchestrator"])

write_access = check_role(["admin", "manager"])

@router.post("/run-all")
def run_all_agents(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Runs all Month 4 AI agents in proper sequence."""
    service = OrchestratorService(db)
    results = service.run_all()
    return results

@router.get("/status")
def get_agent_statuses(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Returns the run status of all agents."""
    service = OrchestratorService(db)
    return service.get_agent_statuses()

@router.get("/collaboration-logs")
def get_collaboration_logs(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Gets agent collaboration history."""
    logs = db.query(AgentCollaborationLog).order_by(AgentCollaborationLog.timestamp.desc()).limit(200).all()
    return [
        {
            "id": log.id,
            "product_id": log.product_id,
            "product_name": log.product.name if log.product else None,
            "source_agent": log.source_agent,
            "target_agent": log.target_agent,
            "shared_data": log.shared_data,
            "collaboration_reason": log.collaboration_reason,
            "timestamp": log.timestamp.isoformat() if log.timestamp else None
        }
        for log in logs
    ]

@router.get("/recommendations")
def get_all_recommendations(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Gets all unified recommendations from all agents."""
    recs = db.query(Recommendation).order_by(Recommendation.created_at.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "product_id": r.product_id,
            "product_name": r.product.name if r.product else None,
            "type": r.type,
            "title": r.title,
            "description": r.description,
            "action_status": r.action_status,
            "impact_score": r.impact_score,
            "confidence_score": r.confidence_score,
            "priority": r.priority,
            "agent_id": r.agent_id,
            "created_at": r.created_at.isoformat() if r.created_at else None
        }
        for r in recs
    ]

@router.get("/recommendations/by-agent/{agent_id}")
def get_recommendations_by_agent(
    agent_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Gets recommendations from a specific agent."""
    recs = db.query(Recommendation).filter(Recommendation.agent_id == agent_id).order_by(Recommendation.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "product_id": r.product_id,
            "product_name": r.product.name if r.product else None,
            "type": r.type,
            "title": r.title,
            "description": r.description,
            "action_status": r.action_status,
            "impact_score": r.impact_score,
            "confidence_score": r.confidence_score,
            "priority": r.priority,
            "agent_id": r.agent_id,
            "created_at": r.created_at.isoformat() if r.created_at else None
        }
        for r in recs
    ]

@router.put("/recommendations/{rec_id}/status")
def update_recommendation_status(
    rec_id: int,
    status: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(write_access)
):
    """Updates the action status of a recommendation (approve/dismiss)."""
    rec = db.query(Recommendation).filter(Recommendation.id == rec_id).first()
    if not rec:
        return {"message": "Recommendation not found"}
    rec.action_status = status
    db.commit()
    return {"message": f"Recommendation {rec_id} updated to '{status}'"}
