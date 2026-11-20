"""
Goal Engine Schemas
Pydantic type-safe models for goal submission, classification, and prioritization.
"""
from __future__ import annotations
from enum import Enum
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
import uuid


class GoalCategory(str, Enum):
    """Supported high-level domain categories for warehouse goals."""
    INVENTORY = "inventory"
    VISION = "vision"
    PREDICTION = "prediction"
    IOT = "iot"
    BUSINESS_INTELLIGENCE = "business_intelligence"
    DEMAND = "demand"
    RISK = "risk"
    COST = "cost"
    PROCUREMENT = "procurement"
    MULTI_DOMAIN = "multi_domain"
    UNKNOWN = "unknown"


class GoalPriority(str, Enum):
    """Priority levels assigned by the Goal Engine."""
    CRITICAL = "critical"   # Immediate action required
    HIGH = "high"           # Same-session execution
    MEDIUM = "medium"       # Next available slot
    LOW = "low"             # Background / deferred


class GoalStatus(str, Enum):
    SUBMITTED = "submitted"
    CLASSIFIED = "classified"
    PLANNING = "planning"
    PLANNED = "planned"
    COMPLETED = "completed"
    FAILED = "failed"
    REJECTED = "rejected"


# ---------------------------------------------------------------------------
# Input / Request
# ---------------------------------------------------------------------------

class GoalInput(BaseModel):
    """Raw goal submitted by an operator or calling system."""
    model_config = {"str_strip_whitespace": True}

    goal_text: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description="Natural-language description of the business goal.",
        examples=["Identify slow-moving inventory and generate a clearance plan."]
    )
    requested_by: str = Field(
        default="system",
        description="Identifier of the operator or sub-system submitting the goal."
    )
    category_hint: Optional[GoalCategory] = Field(
        default=None,
        description="Optional category override; if None, classifier determines category."
    )
    priority_hint: Optional[GoalPriority] = Field(
        default=None,
        description="Optional priority override; if None, engine assigns priority."
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Arbitrary key-value context attached to the goal."
    )
    tags: List[str] = Field(
        default_factory=list,
        description="Optional free-form tags for filtering and discovery."
    )

    @field_validator("goal_text")
    @classmethod
    def goal_text_not_empty(cls, v: str) -> str:
        stripped = v.strip()
        if len(stripped) < 10:
            raise ValueError("goal_text must be at least 10 non-whitespace characters.")
        return stripped


# ---------------------------------------------------------------------------
# Classified / Response
# ---------------------------------------------------------------------------

class ValidationResult(BaseModel):
    """Outcome of the goal validation step."""
    is_valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class GoalClassified(BaseModel):
    """A fully processed goal with classification and priority assigned."""
    goal_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    goal_text: str
    requested_by: str
    category: GoalCategory
    priority: GoalPriority
    status: GoalStatus = GoalStatus.CLASSIFIED
    confidence: float = Field(
        ge=0.0, le=1.0,
        description="Classifier confidence (0.0–1.0) in the assigned category."
    )
    tags: List[str] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = None
    validation: ValidationResult
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True
