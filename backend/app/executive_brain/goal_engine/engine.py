"""
Goal Engine
Accepts, validates, classifies, and prioritizes high-level business goals.
"""
from __future__ import annotations
import logging
from datetime import datetime
from typing import Dict, Optional

from ..schemas.goal_schemas import (
    GoalInput, GoalClassified, GoalStatus, GoalCategory,
    GoalPriority, ValidationResult
)
from .classifiers import GoalClassifier

logger = logging.getLogger("executive_brain.goal_engine")


class GoalValidationError(ValueError):
    """Raised when a submitted goal fails validation."""
    pass


class GoalEngine:
    """
    Entry point for all goal processing in the Executive Brain.

    Responsibilities:
    - Validate raw GoalInput.
    - Classify the goal into a domain category.
    - Assign a priority level.
    - Return a fully formed GoalClassified object.

    This component is stateless by design; it does not persist goals.
    Persistence is the caller's responsibility.
    """

    # Goals that should always be rejected
    _BLOCKED_PATTERNS: list[str] = [
        "delete all",
        "drop database",
        "format disk",
        "shutdown server",
    ]

    def __init__(self) -> None:
        self._classifier = GoalClassifier()
        logger.info("GoalEngine initialised.")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def submit(self, goal_input: GoalInput) -> GoalClassified:
        """
        Process a raw GoalInput and return a GoalClassified.

        Args:
            goal_input: Validated GoalInput from the caller.

        Returns:
            GoalClassified with category, priority, and validation result.

        Raises:
            GoalValidationError: If the goal fails hard validation rules.
        """
        validation = self._validate(goal_input)

        if not validation.is_valid:
            logger.warning(
                "Goal rejected during validation: %s", validation.errors
            )
            classified = GoalClassified(
                goal_text=goal_input.goal_text,
                requested_by=goal_input.requested_by,
                category=GoalCategory.UNKNOWN,
                priority=GoalPriority.LOW,
                confidence=0.0,
                tags=goal_input.tags,
                metadata=goal_input.metadata,
                validation=validation,
                status=GoalStatus.REJECTED,
            )
            return classified

        # --- Classify ---
        if goal_input.category_hint:
            category = goal_input.category_hint
            confidence = 1.0
        else:
            category, confidence = self._classifier.classify_category(goal_input.goal_text)

        # --- Prioritize ---
        priority = (
            goal_input.priority_hint
            if goal_input.priority_hint
            else self._classifier.classify_priority(goal_input.goal_text)
        )

        classified = GoalClassified(
            goal_text=goal_input.goal_text,
            requested_by=goal_input.requested_by,
            category=category,
            priority=priority,
            confidence=confidence,
            tags=goal_input.tags,
            metadata=goal_input.metadata,
            validation=validation,
            status=GoalStatus.CLASSIFIED,
        )

        logger.info(
            "Goal classified | id=%s category=%s priority=%s confidence=%.2f",
            classified.goal_id, category, priority, confidence
        )
        return classified

    def reclassify(
        self,
        classified_goal: GoalClassified,
        new_category: Optional[GoalCategory] = None,
        new_priority: Optional[GoalPriority] = None,
    ) -> GoalClassified:
        """Allow overriding a classification without re-running the full pipeline."""
        if new_category:
            classified_goal.category = new_category.value
        if new_priority:
            classified_goal.priority = new_priority.value
        classified_goal.updated_at = datetime.utcnow()
        logger.info("Goal reclassified | id=%s", classified_goal.goal_id)
        return classified_goal

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _validate(self, goal_input: GoalInput) -> ValidationResult:
        """Run all validation checks and return a ValidationResult."""
        errors: list[str] = []
        warnings: list[str] = []

        # 1. Length check (already enforced by Pydantic, but belt-and-suspenders)
        if len(goal_input.goal_text.strip()) < 10:
            errors.append("goal_text must be at least 10 characters.")

        # 2. Blocked content check
        lower_text = goal_input.goal_text.lower()
        for pattern in self._BLOCKED_PATTERNS:
            if pattern in lower_text:
                errors.append(f"goal_text contains blocked pattern: '{pattern}'.")

        # 3. Soft warnings
        if len(goal_input.goal_text) > 1000:
            warnings.append(
                "goal_text is very long (>1000 chars); consider summarising."
            )
        if not goal_input.tags:
            warnings.append("No tags provided; tagging improves discoverability.")

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
        )
