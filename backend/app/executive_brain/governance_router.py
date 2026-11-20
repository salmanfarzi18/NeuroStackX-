from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.database import get_db

from app.executive_brain.governance.policy_engine_v2 import policy_engine_v2
from app.executive_brain.governance.approval_engine import approval_engine
from app.executive_brain.governance.escalation_engine import escalation_engine
from app.executive_brain.governance.audit_engine import audit_engine
from app.executive_brain.event_bus_integration import EBEventBus
from app.models.eb_models import EBGovPolicy, EBAuditLog, EBRiskAssessment, EBCompliance, EBApproval

router = APIRouter(prefix="/api/v1/executive-brain/governance", tags=["GDCF Governance"])

class RequestApprovalReq(BaseModel):
    goal_id: str
    title: str
    description: str
    risk_level: str

class DecisionReq(BaseModel):
    approval_id: str
    actor: str
    notes: str = ""

class EscalateReq(BaseModel):
    approval_id: str
    reason: str
    target_role: str

@router.post("/request")
def request_approval(req: RequestApprovalReq, db: Session = Depends(get_db)):
    approval_id = approval_engine.create_approval_request(
        req.goal_id, req.title, req.description, req.risk_level
    )
    EBEventBus.publish_approval_required(approval_id, req.risk_level)
    audit_engine.log_event("APPROVAL_REQUESTED", "system", {"approval_id": approval_id, "goal_id": req.goal_id})
    return {"approval_id": approval_id, "status": "PENDING"}

@router.post("/approve")
def approve_request(req: DecisionReq, db: Session = Depends(get_db)):
    approval_engine.process_decision(req.approval_id, "APPROVED", req.actor, req.notes)
    EBEventBus.publish_approval_granted(req.approval_id, req.actor)
    audit_engine.log_event("APPROVAL_GRANTED", req.actor, {"approval_id": req.approval_id, "notes": req.notes})
    return {"status": "APPROVED"}

@router.post("/reject")
def reject_request(req: DecisionReq, db: Session = Depends(get_db)):
    approval_engine.process_decision(req.approval_id, "REJECTED", req.actor, req.notes)
    EBEventBus.publish_approval_rejected(req.approval_id, req.actor, req.notes)
    audit_engine.log_event("APPROVAL_REJECTED", req.actor, {"approval_id": req.approval_id, "notes": req.notes})
    return {"status": "REJECTED"}

@router.post("/escalate")
def escalate_request(req: EscalateReq, db: Session = Depends(get_db)):
    escalation_id = escalation_engine.escalate(req.approval_id, req.reason, req.target_role)
    EBEventBus.publish_escalation_triggered(req.approval_id, req.target_role, req.reason)
    audit_engine.log_event("ESCALATION_TRIGGERED", "system", {"escalation_id": escalation_id, "approval_id": req.approval_id})
    return {"escalation_id": escalation_id, "status": "ESCALATED"}

@router.get("/policies")
def list_policies(db: Session = Depends(get_db)):
    return policy_engine_v2.get_policies()

@router.get("/audit")
def list_audit_logs(db: Session = Depends(get_db)):
    logs = db.query(EBAuditLog).order_by(EBAuditLog.timestamp.desc()).limit(50).all()
    return [{"audit_id": l.audit_id, "event_type": l.event_type, "actor": l.actor, "hash": l.hash_signature, "timestamp": l.timestamp} for l in logs]

@router.get("/risk")
def list_risks(db: Session = Depends(get_db)):
    risks = db.query(EBRiskAssessment).order_by(EBRiskAssessment.created_at.desc()).limit(20).all()
    return [{"assessment_id": r.assessment_id, "goal_id": r.goal_id, "risk_level": r.risk_level, "score": r.score} for r in risks]

@router.get("/compliance")
def list_compliance(db: Session = Depends(get_db)):
    comps = db.query(EBCompliance).order_by(EBCompliance.created_at.desc()).limit(20).all()
    return [{"compliance_id": c.compliance_id, "goal_id": c.goal_id, "passed": c.passed} for c in comps]

@router.get("/status")
def list_pending_approvals(db: Session = Depends(get_db)):
    approvals = db.query(EBApproval).filter_by(status="PENDING").all()
    return [{"approval_id": a.approval_id, "goal_id": a.goal_id, "title": a.title, "risk_level": a.risk_level, "created_at": a.created_at} for a in approvals]
