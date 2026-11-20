"""
Executive Brain – FastAPI Router
Exposes all Executive Brain capabilities via REST API.
Sprint 1: Architecture and interface endpoints only.
"""
from __future__ import annotations
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field

from .goal_engine import GoalEngine
from .planner import Planner
from .task_decomposer import TaskDecomposer
from .agent_registry import AgentRegistry, AgentDescriptor
from .tool_registry import ToolRegistry, ToolDescriptor
from .execution_context import ContextFactory, ContextStore
from .memory_manager import MemoryManager
from .reflection import ReflectionInterface
from .confidence_engine import ConfidenceEngine
from .policy_engine import PolicyEngine
from .schemas import (
    GoalInput, GoalClassified,
    ExecutionPlan, ExecutionContext,
    ReflectionOutcome, RetryStrategy,
    PolicyDecision,
)

logger = logging.getLogger("executive_brain.router")

router = APIRouter(
    prefix="/api/v1/executive-brain",
    tags=["Executive Brain v2.0"],
)

# ---------------------------------------------------------------------------
# Shared singletons (lazy-init on first request)
# ---------------------------------------------------------------------------

def _goal_engine() -> GoalEngine:
    return GoalEngine()

def _planner() -> Planner:
    return Planner()

def _decomposer() -> TaskDecomposer:
    return TaskDecomposer()

def _agent_registry() -> AgentRegistry:
    return AgentRegistry.instance()

def _tool_registry() -> ToolRegistry:
    return ToolRegistry.instance()

def _context_store() -> ContextStore:
    return ContextStore.instance()

def _memory_manager() -> MemoryManager:
    return MemoryManager.instance()

def _reflection() -> ReflectionInterface:
    return ReflectionInterface.instance()

def _confidence_engine() -> ConfidenceEngine:
    return ConfidenceEngine()

def _policy_engine() -> PolicyEngine:
    return PolicyEngine.instance()


# ===========================================================================
# Health
# ===========================================================================

@router.get("/health", summary="Executive Brain health check")
def executive_brain_health() -> Dict[str, Any]:
    """Returns the health status of the Executive Brain subsystem."""
    registry = _agent_registry()
    tool_reg = _tool_registry()
    mem = _memory_manager()
    return {
        "status": "healthy",
        "version": "2.0.0-sprint1",
        "registered_agents": len(registry.list_all()),
        "registered_tools": len(tool_reg.list_all()),
        "memory_stats": mem.stats(),
        "components": [
            "GoalEngine", "Planner", "TaskDecomposer",
            "AgentRegistry", "ToolRegistry", "ExecutionContext",
            "MemoryManager", "ReflectionInterface",
            "ConfidenceEngine", "PolicyEngine",
        ],
    }


# ===========================================================================
# Goal Engine
# ===========================================================================

@router.post(
    "/goals",
    response_model=GoalClassified,
    summary="Submit a business goal",
    status_code=201,
)
def submit_goal(goal_input: GoalInput) -> GoalClassified:
    """
    Accept and classify a high-level business goal.
    Returns the classified goal with category, priority, and confidence.
    """
    engine = _goal_engine()
    classified = engine.submit(goal_input)
    logger.info("Goal submitted | id=%s", classified.goal_id)
    return classified


@router.post(
    "/goals/{goal_id}/plan",
    response_model=ExecutionPlan,
    summary="Create an execution plan for a goal",
    status_code=201,
)
def create_plan_for_goal(
    goal_id: str,
    classified_goal: GoalClassified = Body(...),
) -> ExecutionPlan:
    """
    Convert a classified goal into an ordered execution plan.
    The classified goal must be included in the request body.
    """
    if classified_goal.goal_id != goal_id:
        raise HTTPException(
            status_code=400,
            detail="goal_id in path must match goal_id in request body."
        )
    planner = _planner()
    plan = planner.create_plan(classified_goal)

    # Store context
    ctx = ContextFactory.create(classified_goal, plan)
    _context_store().save(ctx)

    logger.info("Plan created | plan_id=%s context_id=%s", plan.plan_id, ctx.context_id)
    return plan


# ===========================================================================
# Agent Registry
# ===========================================================================

class AgentDescriptorResponse(BaseModel):
    agent_id: str
    name: str
    description: str
    capabilities: List[str]
    module_path: str
    version: str
    is_active: bool
    tags: List[str]


@router.get(
    "/agents",
    summary="List all registered agents",
)
def list_agents(
    capability: Optional[str] = Query(None, description="Filter by capability"),
    active_only: bool = Query(False, description="Return only active agents"),
) -> Dict[str, Any]:
    """List all agents registered in the Agent Registry."""
    registry = _agent_registry()
    if capability:
        agents = registry.discover(capability, active_only=active_only)
    else:
        agents = registry.list_all(active_only=active_only)

    return {
        "total": len(agents),
        "agents": [
            {
                "agent_id": a.agent_id,
                "name": a.name,
                "description": a.description,
                "capabilities": sorted(a.capabilities),
                "module_path": a.module_path,
                "version": a.version,
                "is_active": a.is_active,
                "tags": a.tags,
            }
            for a in agents
        ],
    }


@router.get(
    "/agents/capabilities",
    summary="List all agent capabilities",
)
def list_agent_capabilities() -> Dict[str, Any]:
    """Return the full set of capabilities across all registered agents."""
    registry = _agent_registry()
    return {"capabilities": sorted(registry.list_capabilities())}


@router.get(
    "/agents/{agent_id}",
    summary="Get a specific agent by ID",
)
def get_agent(agent_id: str) -> Dict[str, Any]:
    """Retrieve a single agent descriptor by its ID."""
    registry = _agent_registry()
    agent = registry.get(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found.")
    return {
        "agent_id": agent.agent_id,
        "name": agent.name,
        "description": agent.description,
        "capabilities": sorted(agent.capabilities),
        "module_path": agent.module_path,
        "version": agent.version,
        "is_active": agent.is_active,
        "tags": agent.tags,
        "metadata": agent.metadata,
    }


# ===========================================================================
# Tool Registry
# ===========================================================================

@router.get(
    "/tools",
    summary="List all registered tools",
)
def list_tools(
    capability: Optional[str] = Query(None, description="Filter by capability"),
    available_only: bool = Query(False, description="Return only available tools"),
) -> Dict[str, Any]:
    """List all tools registered in the Tool Registry."""
    registry = _tool_registry()
    if capability:
        tools = registry.find_by_capability(capability, available_only=available_only)
    else:
        tools = registry.list_all(available_only=available_only)

    return {
        "total": len(tools),
        "tools": [
            {
                "tool_id": t.tool_id,
                "name": t.name,
                "description": t.description,
                "capabilities": sorted(t.capabilities),
                "tool_type": t.tool_type,
                "version": t.version,
                "is_available": t.is_available,
                "requires_credentials": t.requires_credentials,
                "tags": t.tags,
            }
            for t in tools
        ],
    }


@router.get(
    "/tools/capabilities",
    summary="List all tool capabilities",
)
def list_tool_capabilities() -> Dict[str, Any]:
    """Return the full set of capabilities across all registered tools."""
    registry = _tool_registry()
    return {"capabilities": sorted(registry.list_capabilities())}


@router.get(
    "/tools/{tool_id}",
    summary="Get a specific tool by ID",
)
def get_tool(tool_id: str) -> Dict[str, Any]:
    """Retrieve a single tool descriptor by its ID."""
    registry = _tool_registry()
    tool = registry.get(tool_id)
    if not tool:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_id}' not found.")
    return {
        "tool_id": tool.tool_id,
        "name": tool.name,
        "description": tool.description,
        "capabilities": sorted(tool.capabilities),
        "tool_type": tool.tool_type,
        "version": tool.version,
        "is_available": tool.is_available,
        "requires_credentials": tool.requires_credentials,
        "tags": tool.tags,
        "metadata": tool.metadata,
    }


# ===========================================================================
# Execution Context
# ===========================================================================

@router.get(
    "/contexts",
    summary="List all execution contexts",
)
def list_contexts() -> Dict[str, Any]:
    """List all active execution contexts."""
    store = _context_store()
    contexts = store.list_all()
    return {
        "total": len(contexts),
        "contexts": [
            {
                "context_id": c.context_id,
                "goal_id": c.goal.goal_id,
                "status": c.status,
                "created_at": c.created_at.isoformat(),
                "task_count": len(c.tasks),
                "overall_confidence": c.overall_confidence,
            }
            for c in contexts
        ],
    }


@router.get(
    "/contexts/{context_id}",
    response_model=ExecutionContext,
    summary="Retrieve an execution context",
)
def get_context(context_id: str) -> ExecutionContext:
    """Retrieve a full execution context by ID."""
    store = _context_store()
    ctx = store.get(context_id)
    if not ctx:
        raise HTTPException(
            status_code=404,
            detail=f"Context '{context_id}' not found."
        )
    return ctx


# ===========================================================================
# Reflection Interface
# ===========================================================================

class ReflectionRequest(BaseModel):
    context_id: str
    task_id: str
    outcome: ReflectionOutcome
    confidence: float = Field(ge=0.0, le=1.0)
    agent_id: Optional[str] = None
    error_message: Optional[str] = None
    retry_suggestion: RetryStrategy = RetryStrategy.MANUAL
    retry_count: int = 0
    observations: List[str] = Field(default_factory=list)
    metrics: Optional[Dict[str, Any]] = None


@router.post(
    "/reflect",
    summary="Record a task reflection",
    status_code=201,
)
def record_reflection(request: ReflectionRequest) -> Dict[str, Any]:
    """Record the outcome of a completed task."""
    reflection = _reflection()
    record = reflection.record(
        context_id=request.context_id,
        task_id=request.task_id,
        outcome=request.outcome,
        confidence=request.confidence,
        agent_id=request.agent_id,
        error_message=request.error_message,
        retry_suggestion=request.retry_suggestion,
        retry_count=request.retry_count,
        observations=request.observations,
        metrics=request.metrics,
    )
    return {
        "reflection_id": record.reflection_id,
        "outcome": record.outcome,
        "confidence": record.confidence,
        "recorded_at": record.recorded_at.isoformat(),
    }


@router.get(
    "/reflect/{context_id}/summary",
    summary="Get reflection summary for a context",
)
def get_reflection_summary(context_id: str) -> Dict[str, Any]:
    """Return the aggregated reflection summary for an execution context."""
    reflection = _reflection()
    summary = reflection.summarise(context_id)
    return {
        "context_id": summary.context_id,
        "total_tasks": summary.total_tasks,
        "succeeded": summary.succeeded,
        "failed": summary.failed,
        "partial": summary.partial,
        "skipped": summary.skipped,
        "average_confidence": summary.average_confidence,
        "overall_outcome": summary.overall_outcome,
        "generated_at": summary.generated_at.isoformat(),
    }


# ===========================================================================
# Confidence Engine
# ===========================================================================

class ConfidenceRequest(BaseModel):
    data_points: int = Field(default=0, ge=0)
    variance: float = Field(default=0.0, ge=0.0)
    sub_scores: Optional[List[float]] = None
    weights: Optional[List[float]] = None


@router.post(
    "/confidence",
    summary="Compute a confidence score",
)
def compute_confidence(request: ConfidenceRequest) -> Dict[str, Any]:
    """
    Compute a confidence score from data metrics or a list of sub-scores.
    If sub_scores are provided, computes a weighted aggregate.
    Otherwise computes from data_points and variance.
    """
    engine = _confidence_engine()
    if request.sub_scores:
        score = engine.score_from_context(
            sub_scores=request.sub_scores,
            weights=request.weights,
        )
    else:
        score = engine.score_from_data(
            data_points=request.data_points,
            variance=request.variance,
        )
    return {
        "value": score.value,
        "normalised": score.normalised,
        "level": score.level,
        "rationale": score.rationale,
        "is_reliable": score.is_reliable,
        "source": score.source,
    }


# ===========================================================================
# Policy Engine
# ===========================================================================

class PolicyEvalRequest(BaseModel):
    action_requested: str
    context: Optional[Dict[str, Any]] = None


@router.post(
    "/policies/evaluate",
    response_model=PolicyDecision,
    summary="Evaluate an action against policies",
)
def evaluate_policy(request: PolicyEvalRequest) -> PolicyDecision:
    """Evaluate a requested action against the active policy set."""
    engine = _policy_engine()
    return engine.evaluate(
        action_requested=request.action_requested,
        context=request.context,
    )


@router.get(
    "/policies",
    summary="List all active policies",
)
def list_policies() -> Dict[str, Any]:
    """List all registered policies in the Policy Engine."""
    engine = _policy_engine()
    policies = engine.list_policies(active_only=False)
    return {
        "total": len(policies),
        "policies": [
            {
                "policy_id": p.policy_id,
                "name": p.name,
                "action": p.action,
                "description": p.description,
                "parameters": p.parameters,
                "is_active": p.is_active,
                "priority": p.priority,
            }
            for p in policies
        ],
    }
