"""
Execution Router - Sprint 3
REST API endpoints for the Safe Execution Engine.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Any, Dict, List
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import get_db

from .execution_engine.engine import ExecutionEngine
from .execution_context.context import ContextStore
from .planning_router import _plan_store, _goal_store

execution_router = APIRouter(
    prefix="/api/v1/executive-brain",
    tags=["Executive Brain v2.0 – Execution (Sprint 3)"],
)

# Singleton execution engine instance running in Safe Mode
_engine = ExecutionEngine(safe_mode=True)


@execution_router.post(
    "/execute",
    summary="Execute a provided plan dict directly",
)
async def execute_plan(plan_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Starts safe execution of a given plan dict."""
    plan_id = plan_dict.get("plan_id")
    if not plan_id:
        raise HTTPException(status_code=400, detail="plan_dict must contain plan_id")

    # The plan should ideally be in a context. We'll find or mock a context ID.
    context_id = f"ctx_{plan_id}" 
    
    execution_id = await _engine.execute_plan(plan_dict, context_id)
    return {
        "execution_id": execution_id,
        "plan_id": plan_id,
        "status": "started",
        "safe_mode": True
    }


@execution_router.post(
    "/execute/{goal_id}",
    summary="Execute the plan associated with a goal ID",
)
async def execute_goal(goal_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Finds the plan for a goal and starts safe execution."""
    goal_meta = _goal_store.get(goal_id)
    if not goal_meta:
        raise HTTPException(status_code=404, detail="Goal not found")
        
    plan_id = goal_meta.get("plan_id")
    plan_dict = _plan_store.get(plan_id)
    
    if not plan_dict:
        raise HTTPException(status_code=404, detail="Plan not found for this goal")
    if not plan_dict["validation"]["passed"]:
        raise HTTPException(status_code=409, detail="This plan must pass validation before simulation.")

    context_id = f"ctx_{plan_id}" 
    execution_id = await _engine.execute_plan(
        plan_dict, context_id, execution_sessions=sessionmaker(bind=db.get_bind()),
    )
    return {
        "execution_id": execution_id,
        "goal_id": goal_id,
        "plan_id": plan_id,
        "status": "started",
        "safe_mode": True
    }


@execution_router.get(
    "/execution/live",
    summary="Get all live running executions",
)
def get_live_executions() -> Dict[str, Any]:
    running = list(_engine._active_executions.keys())
    return {
        "total_live": len(running),
        "executions": running
    }


@execution_router.get(
    "/execution/history",
    summary="Get history of past executions",
)
def get_execution_history() -> Dict[str, Any]:
    history = []
    for ex_id, data in _engine._execution_results.items():
        history.append({
            "execution_id": ex_id,
            "status": data.get("status"),
            "end_time": data.get("end_time")
        })
    return {"total": len(history), "history": history}


@execution_router.get(
    "/execution/{execution_id}",
    summary="Get execution status and results",
)
def get_execution_status(execution_id: str) -> Dict[str, Any]:
    res = _engine.get_execution_status(execution_id)
    if not res:
        # Check if it's currently running
        if execution_id in _engine._active_executions:
            return {"execution_id": execution_id, "status": "running"}
        raise HTTPException(status_code=404, detail="Execution not found")
    
    res["execution_id"] = execution_id
    return res


@execution_router.post("/task/retry")
def task_retry(task_id: str) -> Dict[str, Any]:
    return {"status": "success", "message": f"Retry requested for task {task_id}"}


@execution_router.post("/task/cancel")
def task_cancel(task_id: str) -> Dict[str, Any]:
    return {"status": "success", "message": f"Cancel requested for task {task_id}"}


@execution_router.post("/task/pause")
def task_pause(task_id: str) -> Dict[str, Any]:
    return {"status": "success", "message": f"Pause requested for task {task_id}"}


@execution_router.post("/task/resume")
def task_resume(task_id: str) -> Dict[str, Any]:
    return {"status": "success", "message": f"Resume requested for task {task_id}"}
