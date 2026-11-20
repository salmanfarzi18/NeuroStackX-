from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.database import get_db

from app.executive_brain.autonomous.autonomous_action_engine import autonomous_action_engine
from app.executive_brain.autonomous.feature_flags import feature_flag_engine
from app.executive_brain.autonomous.rollback_engine import rollback_engine
from app.models.eb_models import EBAutonomousExecution, EBRollback

router = APIRouter(prefix="/api/v1/executive-brain/autonomous", tags=["CAEO Autonomous Execution"])

class ExecuteReq(BaseModel):
    goal_id: str
    workflow_type: str
    required_flag: str
    payload: Dict[str, Any]

class RollbackReq(BaseModel):
    execution_id: str
    reason: str

class FeatureFlagUpdateReq(BaseModel):
    flag_key: str
    is_enabled: bool

@router.post("/execute")
def execute_workflow(req: ExecuteReq):
    result = autonomous_action_engine.execute_workflow(req.goal_id, req.workflow_type, req.required_flag, req.payload)
    return result

@router.post("/rollback")
def manual_rollback(req: RollbackReq):
    rollback_id = rollback_engine.execute_rollback(req.execution_id, req.reason)
    return {"status": "ROLLED_BACK", "rollback_id": rollback_id}

@router.get("/history")
def list_history(db: Session = Depends(get_db)):
    executions = db.query(EBAutonomousExecution).order_by(EBAutonomousExecution.started_at.desc()).limit(50).all()
    return [{
        "execution_id": ex.execution_id,
        "goal_id": ex.goal_id,
        "workflow_type": ex.workflow_type,
        "status": ex.status,
        "started_at": ex.started_at,
        "completed_at": ex.completed_at
    } for ex in executions]

@router.get("/status")
def list_active_operations(db: Session = Depends(get_db)):
    executions = db.query(EBAutonomousExecution).filter(EBAutonomousExecution.status.in_(["PENDING", "RUNNING"])).all()
    return [{"execution_id": ex.execution_id, "status": ex.status, "workflow_type": ex.workflow_type} for ex in executions]

@router.get("/feature-flags")
def list_feature_flags():
    return feature_flag_engine.get_all_flags()

@router.put("/feature-flags")
def update_feature_flag(req: FeatureFlagUpdateReq):
    success = feature_flag_engine.set_flag(req.flag_key, req.is_enabled)
    if not success:
        raise HTTPException(status_code=404, detail="Feature flag not found")
    return {"status": "UPDATED", "flag_key": req.flag_key, "is_enabled": req.is_enabled}
