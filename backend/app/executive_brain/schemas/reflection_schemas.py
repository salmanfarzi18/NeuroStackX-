"""
Reflection Interface Schemas
Pydantic models for recording task outcomes, confidence, and observations.
"""
from __future__ import annotations
from enum import Enum
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field
import uuid


class ReflectionOutcome(str, Enum):
    """Result of executing a task."""
    SUCCESS = "success"
    FAILURE = "failure"
    PARTIAL = "partial"     # Task partially succeeded
    SKIPPED = "skipped"     # Deliberately not run


class RetryStrategy(str, Enum):
    """Suggested retry approach when a task fails."""
    IMMEDIATE = "immediate"         # Retry right away
    BACKOFF = "backoff"             # Exponential backoff
    MANUAL = "manual"               # Human intervention required
    ESCALATE = "escalate"           # Escalate to higher authority
    ABANDON = "abandon"             # Do not retry


class ReflectionRecord(BaseModel):
    """
    A structured record of what happened when a task was executed.
    Produced by the ReflectionInterface after a task attempt.
    """
    reflection_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    context_id: str = Field(..., description="Execution context this reflection belongs to.")
    task_id: str = Field(..., description="The task that was reflected upon.")
    agent_id: Optional[str] = Field(
        default=None,
        description="Agent that executed the task (if applicable)."
    )
    outcome: ReflectionOutcome
    confidence: float = Field(
        ge=0.0, le=1.0,
        description="Confidence that the recorded outcome is correct."
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Human-readable error detail on failure."
    )
    error_code: Optional[str] = Field(
        default=None,
        description="Machine-readable error code for automated handling."
    )
    retry_suggestion: RetryStrategy = RetryStrategy.MANUAL
    retry_count: int = Field(default=0, ge=0)
    max_retries: int = Field(default=3, ge=0)
    observations: List[str] = Field(
        default_factory=list,
        description="Free-form observations collected during execution."
    )
    metrics: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Arbitrary numeric or structured metrics (e.g. duration_ms, records_processed)."
    )
    recorded_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True


class ReflectionSummary(BaseModel):
    """Aggregate reflection summary for a full execution context."""
    context_id: str
    total_tasks: int
    succeeded: int
    failed: int
    partial: int
    skipped: int
    average_confidence: float = Field(ge=0.0, le=1.0)
    overall_outcome: ReflectionOutcome
    records: List[ReflectionRecord] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.utcnow)
