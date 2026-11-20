"""
Execution Context Schemas
Pydantic model for the shared execution state object.
"""
from __future__ import annotations
from enum import Enum
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field
import uuid

from .goal_schemas import GoalClassified
from .plan_schemas import ExecutionPlan, PlanTask


class ContextStatus(str, Enum):
    CREATED = "created"
    PLANNING = "planning"
    EXECUTING = "executing"
    PAUSED = "paused"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentAssignment(BaseModel):
    """Maps a task to an assigned agent."""
    task_id: str
    agent_id: str
    agent_name: str
    agent_capability: str
    assigned_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "assigned"


class ToolUsageRecord(BaseModel):
    """Records a tool invocation within the execution context."""
    task_id: str
    tool_id: str
    tool_name: str
    tool_capability: str
    invoked_at: datetime = Field(default_factory=datetime.utcnow)
    result_summary: Optional[str] = None
    success: bool = False


class IntermediateResult(BaseModel):
    """Partial result produced during task execution."""
    task_id: str
    produced_by: str = Field(..., description="Agent ID or tool ID that produced this.")
    result_key: str = Field(..., description="Semantic key identifying this result.")
    result_value: Any
    confidence: float = Field(ge=0.0, le=1.0, default=1.0)
    produced_at: datetime = Field(default_factory=datetime.utcnow)


class HistoryEntry(BaseModel):
    """A timestamped log entry in the execution history."""
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    event_type: str  # e.g. "goal_submitted", "task_started", "reflection_recorded"
    actor: str       # Agent ID, tool ID, or "system"
    message: str
    payload: Optional[Dict[str, Any]] = None


class ExecutionContext(BaseModel):
    """
    Central shared state object for a goal's entire lifecycle.
    Passed between components by reference; never duplicated.
    """
    context_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    goal: GoalClassified
    plan: Optional[ExecutionPlan] = None
    tasks: List[PlanTask] = Field(default_factory=list)
    
    # Execution Tracking (Sprint 3)
    execution_id: Optional[str] = None
    running_tasks: List[str] = Field(default_factory=list)
    completed_tasks: List[str] = Field(default_factory=list)
    failed_tasks: List[str] = Field(default_factory=list)
    
    agent_assignments: List[AgentAssignment] = Field(default_factory=list)
    tool_usage: List[ToolUsageRecord] = Field(default_factory=list)
    intermediate_results: List[IntermediateResult] = Field(default_factory=list)
    overall_confidence: float = Field(
        default=1.0, ge=0.0, le=1.0,
        description="Aggregate confidence across all completed tasks."
    )
    status: ContextStatus = ContextStatus.CREATED
    history: List[HistoryEntry] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def add_history(self, event_type: str, actor: str, message: str,
                    payload: Optional[Dict[str, Any]] = None) -> None:
        """Appends a new history entry in-place."""
        self.history.append(HistoryEntry(
            event_type=event_type,
            actor=actor,
            message=message,
            payload=payload
        ))
        self.updated_at = datetime.utcnow()

    class Config:
        use_enum_values = True
