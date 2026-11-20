"""
Plan & Task Schemas
Pydantic models for execution plans and decomposed tasks.
"""
from __future__ import annotations
from enum import Enum
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field
import uuid


class TaskStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    BLOCKED = "blocked"          # Dependency not met


class TaskPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class EffortLevel(str, Enum):
    """Coarse-grained effort estimate for a task."""
    TRIVIAL = "trivial"         # < 5 seconds
    SMALL = "small"             # 5–30 seconds
    MEDIUM = "medium"           # 30–120 seconds
    LARGE = "large"             # 2–10 minutes
    EXTRA_LARGE = "extra_large" # > 10 minutes


class PlanStatus(str, Enum):
    DRAFT = "draft"
    READY = "ready"
    EXECUTING = "executing"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


# ---------------------------------------------------------------------------
# Task Dependency
# ---------------------------------------------------------------------------

class TaskDependency(BaseModel):
    """Declares that a task depends on another task's completion."""
    depends_on_task_id: str = Field(..., description="ID of the prerequisite task.")
    dependency_type: str = Field(
        default="finish_to_start",
        description="Dependency type: finish_to_start | start_to_start | finish_to_finish"
    )
    is_hard_dependency: bool = Field(
        default=True,
        description="If True, blocked task cannot start until dependency completes."
    )


# ---------------------------------------------------------------------------
# Plan Task
# ---------------------------------------------------------------------------

class PlanTask(BaseModel):
    """A single executable work item within an execution plan."""
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    plan_id: str = Field(..., description="Parent plan's ID.")
    title: str = Field(..., description="Short human-readable task name.")
    description: str = Field(default="", description="Detailed task description.")
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.PENDING

    # Decomposition metadata
    estimated_effort: EffortLevel = EffortLevel.MEDIUM
    estimated_effort_seconds: Optional[int] = Field(
        default=None,
        description="Numeric estimate in seconds (overrides effort enum when provided)."
    )
    required_agent_capability: Optional[str] = Field(
        default=None,
        description="Capability string needed from an agent (e.g. 'inventory', 'vision')."
    )
    required_tool_capability: Optional[str] = Field(
        default=None,
        description="Capability string needed from a tool (e.g. 'database', 'ocr')."
    )

    # Execution metadata
    dependencies: List[TaskDependency] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    order_index: int = Field(default=0, description="Position within the plan's task list.")
    is_checkpoint: bool = Field(
        default=False,
        description="If True, planner pauses here for human or automated review."
    )
    metadata: Optional[Dict[str, Any]] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True


# ---------------------------------------------------------------------------
# Execution Plan
# ---------------------------------------------------------------------------

class ExecutionPlan(BaseModel):
    """A fully constructed execution plan derived from a classified goal."""
    plan_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    goal_id: str = Field(..., description="ID of the classified goal this plan serves.")
    title: str = Field(..., description="Human-readable plan title.")
    description: str = Field(default="", description="What this plan achieves.")
    status: PlanStatus = PlanStatus.DRAFT
    tasks: List[PlanTask] = Field(default_factory=list)
    total_tasks: int = Field(default=0)
    estimated_total_seconds: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def model_post_init(self, __context: Any) -> None:
        self.total_tasks = len(self.tasks)

    class Config:
        use_enum_values = True
