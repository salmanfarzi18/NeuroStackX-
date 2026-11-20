"""
Policy Engine Schemas
Pydantic models for policy definitions and evaluation decisions.
"""
from __future__ import annotations
from enum import Enum
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field
import uuid


class PolicyAction(str, Enum):
    """The type of action a policy governs."""
    APPROVAL = "approval"
    RETRY = "retry"
    ESCALATION = "escalation"
    EXECUTION_LIMIT = "execution_limit"
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"


class PolicyDecisionOutcome(str, Enum):
    """Result of evaluating a policy."""
    APPROVED = "approved"
    DENIED = "denied"
    ESCALATE = "escalate"
    PENDING_HUMAN = "pending_human"
    RETRY_ALLOWED = "retry_allowed"
    RETRY_EXHAUSTED = "retry_exhausted"


class PolicyDefinition(BaseModel):
    """A single named policy rule."""
    policy_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., description="Unique policy name (e.g. 'max_retries').")
    action: PolicyAction
    description: str = Field(default="")
    parameters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Policy-specific parameters (e.g. {'max': 3})."
    )
    is_active: bool = True
    priority: int = Field(default=10, description="Lower number = higher priority.")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True


class PolicyDecision(BaseModel):
    """Result of evaluating one or more policies against an action."""
    decision_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    action_requested: str = Field(..., description="The action that was evaluated.")
    policies_evaluated: List[str] = Field(
        default_factory=list,
        description="Names of policies that were consulted."
    )
    outcome: PolicyDecisionOutcome
    reason: str = Field(default="", description="Human-readable explanation.")
    allow_execution: bool = Field(
        default=False,
        description="True if the action is approved to proceed."
    )
    metadata: Optional[Dict[str, Any]] = None
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True
