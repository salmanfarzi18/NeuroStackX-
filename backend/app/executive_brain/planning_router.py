"""
Executive Brain – Sprint 2 Planning API Router
5 planning endpoints added alongside Sprint 1 endpoints.
"""
from __future__ import annotations
import json
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.eb_models import EBGoal, EBPlan

from .classification import EnhancedGoalClassifier
from .planner.planner2 import PlannerEngine
from .agent_selector import AgentSelector
from .tool_selector import ToolSelector
from .dependency_graph import DependencyGraph
from .plan_visualizer import PlanVisualizer
from .planner_validator import PlannerValidator
from .task_queue import TaskQueueService
from .agent_registry import AgentRegistry
from .tool_registry import ToolRegistry
from .policy_engine import PolicyEngine

logger = logging.getLogger("executive_brain.planning_router")

planning_router = APIRouter(
    prefix="/api/v1/executive-brain",
    tags=["Executive Brain v2.0 – Planning"],
)

# ─── Shared singletons ──────────────────────────────────────────────────────

_planner_engine = PlannerEngine()
_agent_selector = AgentSelector()
_tool_selector = ToolSelector()
_validator = PlannerValidator()
_task_queue = TaskQueueService()
_visualizer = PlanVisualizer()

# ─── In-memory plan store (Sprint 2 persistence; Sprint 3 will be DB-only) ──
_plan_store: Dict[str, Dict[str, Any]] = {}
_goal_store: Dict[str, Dict[str, Any]] = {}


# ============================================================================
# Request Models
# ============================================================================

class PlanRequest(BaseModel):
    goal_text: str = Field(..., min_length=5, max_length=2000)
    requested_by: str = Field(default="system")
    tags: List[str] = Field(default_factory=list)


# ============================================================================
# POST /plan – Submit goal and get full execution plan
# ============================================================================

@planning_router.post(
    "/plan",
    summary="Submit a goal and receive a full execution plan",
    status_code=201,
)
def create_plan(request: PlanRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Pipeline:
    1. Classify goal (8-domain, business metadata)
    2. Generate multi-mode execution plan
    3. Select agents per task
    4. Select tools per task
    5. Build dependency graph
    6. Validate plan
    7. Visualise (JSON nodes + edges)
    8. Enqueue tasks (in-memory)
    9. Return complete response
    """
    # 1. Classify
    meta = EnhancedGoalClassifier.classify(request.goal_text)

    # 2. Generate plan
    plan = _planner_engine.plan(
        goal_text=request.goal_text,
        requested_by=request.requested_by,
        extra_tags=request.tags,
    )
    plan_dict = plan.to_dict()

    # 3 & 4. Select agents + tools for each task
    tasks_with_agents = _agent_selector.select_for_tasks(plan_dict["tasks"])
    tasks_with_all = _tool_selector.select_for_tasks(tasks_with_agents)
    plan_dict["tasks"] = tasks_with_all

    # 5. Build dependency graph
    graph = DependencyGraph()
    graph.add_nodes_from_tasks(plan_dict["tasks"])
    graph_json = graph.to_json()
    graph_summary = graph.summary()
    plan_dict["graph"] = graph_json

    # 6. Validate
    validation = _validator.validate(plan_dict, classified_meta=meta)
    plan_dict["validation"] = validation.to_dict()
    plan_dict["validation_passed"] = validation.passed

    # 7. Visualise
    viz = _visualizer.to_json(plan_dict, graph_json)
    timeline = _visualizer.to_timeline(plan_dict)
    summary_text = _visualizer.to_summary(plan_dict)

    db.add(EBPlan(
        plan_id=plan.plan_id,
        title=request.goal_text[:500],
        total_tasks=len(plan_dict["tasks"]),
        estimated_total_seconds=plan.estimated_total_seconds,
        validation_passed=validation.passed,
        validation_report_json=json.dumps(plan_dict["validation"]),
        graph_json=json.dumps(graph_json),
        goal=EBGoal(
            goal_id=plan.goal_id,
            goal_text=request.goal_text,
            requested_by=request.requested_by[:100],
            category=meta["category"],
            priority=meta["priority"],
            business_value=meta["business_value"],
            urgency_hours=meta["urgency_hours"],
            risk_level=meta["risk_level"],
            expected_outcome=meta["expected_outcome"],
            confidence=meta["confidence"],
            tags=json.dumps(request.tags),
        ),
    ))
    db.commit()

    # 8. Enqueue tasks
    _task_queue.enqueue_plan_tasks(plan_dict["tasks"])

    # 9. Store for GET retrieval
    _plan_store[plan.plan_id] = plan_dict
    _goal_store[plan.goal_id] = {
        "goal_id": plan.goal_id,
        "goal_text": request.goal_text,
        "requested_by": request.requested_by,
        "category": meta["category"],
        "priority": meta["priority"],
        "business_value": meta["business_value"],
        "urgency_hours": meta["urgency_hours"],
        "risk_level": meta["risk_level"],
        "expected_outcome": meta["expected_outcome"],
        "confidence": meta["confidence"],
        "plan_id": plan.plan_id,
    }

    logger.info(
        "Plan created via API | plan_id=%s goal_id=%s tasks=%d",
        plan.plan_id, plan.goal_id, len(plan_dict["tasks"])
    )

    return {
        "plan_id": plan.plan_id,
        "goal_id": plan.goal_id,
        "goal_text": request.goal_text,
        "category": meta["category"],
        "priority": meta["priority"],
        "business_value": meta["business_value"],
        "urgency_hours": meta["urgency_hours"],
        "risk_level": meta["risk_level"],
        "expected_outcome": meta["expected_outcome"],
        "confidence": meta["confidence"],
        "status": "ready",
        "total_tasks": len(plan_dict["tasks"]),
        "estimated_total_seconds": plan.estimated_total_seconds,
        "validation": validation.to_dict(),
        "tasks": plan_dict["tasks"],
        "graph": graph_json,
        "graph_summary": graph_summary,
        "visualization": viz,
        "timeline": timeline,
        "summary_text": summary_text,
    }


# ============================================================================
# GET /plan/{plan_id}
# ============================================================================

@planning_router.get(
    "/plan/{plan_id}",
    summary="Retrieve a plan by ID",
)
def get_plan(plan_id: str) -> Dict[str, Any]:
    """Retrieve a full execution plan by plan_id."""
    plan = _plan_store.get(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail=f"Plan '{plan_id}' not found.")
    return plan


# ============================================================================
# GET /tasks/{goal_id}
# ============================================================================

@planning_router.get(
    "/tasks/{goal_id}",
    summary="Get task queue for a goal",
)
def get_tasks_for_goal(goal_id: str) -> Dict[str, Any]:
    """Return all tasks queued for a given goal_id."""
    tasks = _task_queue.get_by_goal(goal_id)
    if not tasks:
        # Try plan store
        for plan in _plan_store.values():
            if plan.get("goal_id") == goal_id:
                tasks = plan.get("tasks", [])
                break
    return {
        "goal_id": goal_id,
        "total": len(tasks),
        "tasks": tasks,
        "queue_stats": _task_queue.queue_stats(),
    }


# ============================================================================
# GET /task-graph/{goal_id}
# ============================================================================

@planning_router.get(
    "/task-graph/{goal_id}",
    summary="Get dependency graph for a goal",
)
def get_task_graph(goal_id: str) -> Dict[str, Any]:
    """Return the DAG JSON representation for a goal's tasks."""
    tasks: List[Dict[str, Any]] = []
    for plan in _plan_store.values():
        if plan.get("goal_id") == goal_id:
            tasks = plan.get("tasks", [])
            break

    if not tasks:
        raise HTTPException(
            status_code=404,
            detail=f"No tasks found for goal_id '{goal_id}'."
        )

    graph = DependencyGraph()
    graph.add_nodes_from_tasks(tasks)
    graph_json = graph.to_json()
    summary = graph.summary()
    issues = graph.validate()

    return {
        "goal_id": goal_id,
        "graph": graph_json,
        "summary": summary,
        "validation_issues": issues,
    }


# ============================================================================
# GET /planner/status
# ============================================================================

@planning_router.get(
    "/planner/status",
    summary="Get planner engine status",
)
def planner_status() -> Dict[str, Any]:
    """Return the current status of all planning subsystems."""
    agent_reg = AgentRegistry.instance()
    tool_reg = ToolRegistry.instance()
    policy_eng = PolicyEngine.instance()

    return {
        "status": "operational",
        "version": "2.0.0-sprint2",
        "subsystems": {
            "classifier": {
                "status": "operational",
                "domains": 8,
                "model": "keyword-heuristic",
            },
            "planner_engine": {
                "status": "operational",
                "templates": 10,
                "task_modes": ["sequential", "parallel", "conditional", "dependent"],
            },
            "agent_registry": {
                "status": "operational",
                "total_agents": len(agent_reg.list_all()),
                "active_agents": len(agent_reg.list_all(active_only=True)),
            },
            "tool_registry": {
                "status": "operational",
                "total_tools": len(tool_reg.list_all()),
                "available_tools": len(tool_reg.list_all(available_only=True)),
            },
            "task_queue": {
                "status": "operational",
                "stats": _task_queue.queue_stats(),
                "total_plans": len(_plan_store),
            },
            "dependency_graph": {
                "status": "operational",
                "algorithm": "Kahn (topological sort)",
            },
            "validator": {
                "status": "operational",
                "checks": ["invalid_goal", "missing_agents", "missing_tools",
                           "circular_dependencies", "invalid_policies"],
            },
            "policy_engine": {
                "status": "operational",
                "active_policies": len(policy_eng.list_policies(active_only=True)),
            },
        },
        "plans_in_memory": len(_plan_store),
        "goals_processed": len(_goal_store),
    }
