from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.routers.auth import get_current_user, check_role
from app.models.models import (
    User, WarehouseIncident, WarehouseDecision, WarehouseAgentRun, WarehouseHealthHistory,
    AgentRegistry, WorkflowExecution, TaskQueue, OrchestratorApproval
)
from .service import OrchestratorAgentService
from .analytics_engine import AnalyticsEngine
from .approval_manager import ApprovalManager
from .schemas import (
    OrchestratorRunResponse,
    WarehouseHealthResponse,
    WarehouseIncidentResponse,
    WarehouseDecisionResponse,
    WarehouseTimelineResponse,
    WarehouseAgentRunResponse
)
from datetime import datetime

router = APIRouter(prefix="/api/orchestrator", tags=["Warehouse Orchestrator"])

write_access = check_role(["admin", "manager"])

# Request Schema for Event Publishing
class EventPublishRequest(BaseModel):
    event_type: str
    payload: Dict[str, Any] = {}

class RespondApprovalRequest(BaseModel):
    action: str # APPROVED or REJECTED
    rejection_reason: Optional[str] = None

@router.post("/run", response_model=OrchestratorRunResponse)
def run_orchestrated_pipeline(
    db: Session = Depends(get_db),
    current_user: User = Depends(write_access)
):
    """
    Executes the entire autonomous agent fleet sequentially,
    resolves conflicts, logs incidents, and recalculates warehouse health.
    """
    service = OrchestratorAgentService(db)
    return service.run_orchestrated_pipeline()

@router.get("/health", response_model=WarehouseHealthResponse)
def get_current_health(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves the most recent warehouse health scores or calculates them dynamically.
    """
    latest = db.query(WarehouseHealthHistory).order_by(WarehouseHealthHistory.created_at.desc()).first()
    if latest:
        from app.models.models import Recommendation
        pending_orders = db.query(Recommendation).filter(
            Recommendation.agent_id == "procurement_agent",
            Recommendation.action_status == "Pending"
        ).count()
        supplier_risks = db.query(Recommendation).filter(
            Recommendation.agent_id == "risk_agent",
            Recommendation.title.like("%Supplier%")
        ).count()
        
        proc_score = max(0, 100 - (pending_orders * 5))
        supp_score = max(0, 100 - (supplier_risks * 15))
        
        return WarehouseHealthResponse(
            overall_score=latest.overall_score,
            inventory_score=latest.inventory_score,
            expiry_score=latest.expiry_score,
            promotion_score=latest.promotion_score,
            vision_score=latest.vision_score,
            demand_score=latest.demand_score,
            procurement_score=float(proc_score),
            supplier_score=float(supp_score)
        )
    
    service = OrchestratorAgentService(db)
    res = service.health_engine.calculate_health()
    return WarehouseHealthResponse(**res)

@router.get("/incidents", response_model=List[WarehouseIncidentResponse])
def get_incidents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Gets all active or recent warehouse incidents.
    """
    incidents = db.query(WarehouseIncident).order_by(WarehouseIncident.created_at.desc()).limit(100).all()
    response = []
    for inc in incidents:
        response.append(WarehouseIncidentResponse(
            id=inc.id,
            incident_type=inc.incident_type,
            severity=inc.severity,
            product_id=inc.product_id,
            product_name=inc.product.name if inc.product else "System",
            description=inc.description,
            recommended_action=inc.recommended_action,
            status=inc.status,
            created_at=inc.created_at
        ))
    return response

@router.put("/incidents/{id}/resolve")
def resolve_incident(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(write_access)
):
    """
    Marks an active incident as resolved.
    """
    incident = db.query(WarehouseIncident).filter(WarehouseIncident.id == id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    incident.status = "Resolved"
    db.commit()
    return {"message": f"Incident {id} marked as Resolved"}

@router.get("/decisions", response_model=List[WarehouseDecisionResponse])
def get_decisions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Gets recent generated executive decisions.
    """
    return db.query(WarehouseDecision).order_by(WarehouseDecision.created_at.desc()).limit(100).all()

@router.put("/decisions/{id}/approve", response_model=WarehouseDecisionResponse)
def approve_decision(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(write_access)
):
    """
    Approves an executive decision.
    """
    decision = db.query(WarehouseDecision).filter(WarehouseDecision.id == id).first()
    if not decision:
        raise HTTPException(status_code=404, detail="Decision not found")
    decision.status = "Approved"
    decision.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(decision)
    return decision

@router.put("/decisions/{id}/dismiss", response_model=WarehouseDecisionResponse)
def dismiss_decision(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(write_access)
):
    """
    Dismisses/rejects an executive decision.
    """
    decision = db.query(WarehouseDecision).filter(WarehouseDecision.id == id).first()
    if not decision:
        raise HTTPException(status_code=404, detail="Decision not found")
    decision.status = "Dismissed"
    decision.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(decision)
    return decision

@router.get("/timeline", response_model=List[WarehouseTimelineResponse])
def get_timeline(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves the normalized activity timeline events.
    """
    analytics = AnalyticsEngine(db)
    return analytics.get_timeline()

@router.get("/analytics")
def get_analytics_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves the full analytics summary (distribution, performance, trends).
    """
    analytics = AnalyticsEngine(db)
    return analytics.get_analytics_summary()

@router.get("/runs", response_model=List[WarehouseAgentRunResponse])
def get_agent_runs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves execution logs of all agents.
    """
    return db.query(WarehouseAgentRun).order_by(WarehouseAgentRun.created_at.desc()).limit(100).all()

# ==========================================
# PHASE 14 AUTONOMOUS ORCHESTRATOR ENDPOINTS
# ==========================================

@router.get("/agents")
def get_agents_registry(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves all registered agents and their statuses, seeding defaults if empty."""
    service = OrchestratorAgentService(db)
    service.register_agents()
    service.update_registry_queues()
    return db.query(AgentRegistry).all()

@router.get("/workflows")
def get_workflows_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Gets all executed or running workflows."""
    return db.query(WorkflowExecution).order_by(WorkflowExecution.created_at.desc()).limit(100).all()

@router.get("/workflows/{id}")
def get_workflow_details(
    id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Gets details and tasks for a specific workflow execution."""
    wf = db.query(WorkflowExecution).filter(WorkflowExecution.id == id).first()
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow execution not found")
    tasks = db.query(TaskQueue).filter(TaskQueue.workflow_id == id).all()
    return {"workflow": wf, "tasks": tasks}

@router.get("/queue")
def get_task_queue(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Gets the active tasks queue."""
    return db.query(TaskQueue).order_by(TaskQueue.created_at.desc()).limit(100).all()

@router.post("/publish")
def publish_event(
    req: EventPublishRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(write_access)
):
    """Publishes an event to the orchestrator to trigger a workflow."""
    service = OrchestratorAgentService(db)
    workflow_info = service.publish_event(req.event_type, req.payload)
    return {"message": f"Event {req.event_type} published successfully.", "workflow": workflow_info}

@router.get("/approvals")
def get_approvals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Gets all approvals (Pending, Approved, Rejected, Executed)."""
    return db.query(OrchestratorApproval).order_by(OrchestratorApproval.created_at.desc()).all()

@router.post("/approvals/{id}/respond")
def respond_to_approval(
    id: int,
    req: RespondApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(write_access)
):
    """Allows manager/admin to Approve or Reject a pending workflow action."""
    manager = ApprovalManager(db)
    try:
        result = manager.respond_to_approval(id, req.action, current_user.id, req.rejection_reason)
        return result
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))

@router.get("/analytics/dashboard")
def get_orchestrator_dashboard_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves high-level orchestration health statistics and throughput metrics."""
    service = OrchestratorAgentService(db)
    return service.get_orchestrator_analytics()
