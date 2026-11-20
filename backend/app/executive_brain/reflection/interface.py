"""
Reflection Interface
Standard interface for validating completed tasks and recording outcomes.
Sprint 1: Recording and storage only. No learning or self-improvement.
"""
from __future__ import annotations
import logging
import threading
from typing import Dict, List, Optional, Any
from datetime import datetime

from ..schemas.reflection_schemas import (
    ReflectionRecord, ReflectionOutcome, RetryStrategy, ReflectionSummary
)
from ..schemas.plan_schemas import PlanTask

logger = logging.getLogger("executive_brain.reflection")


class ReflectionInterface:
    """
    Standard interface for recording task execution outcomes.

    All agents write reflections here post-execution. The interface
    normalises, validates, and stores each ReflectionRecord.

    Thread-safe singleton — use ReflectionInterface.instance().
    Sprint 1 scope: Record and retrieve only. No learning engine.
    """

    _instance: Optional["ReflectionInterface"] = None
    _lock: threading.Lock = threading.Lock()

    def __init__(self) -> None:
        # In-memory store keyed by context_id
        self._store: Dict[str, List[ReflectionRecord]] = {}
        self._rw_lock = threading.RLock()
        logger.info("ReflectionInterface initialised.")

    @classmethod
    def instance(cls) -> "ReflectionInterface":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    # ------------------------------------------------------------------
    # Core Recording API
    # ------------------------------------------------------------------

    def record(
        self,
        context_id: str,
        task_id: str,
        outcome: ReflectionOutcome,
        confidence: float,
        agent_id: Optional[str] = None,
        error_message: Optional[str] = None,
        error_code: Optional[str] = None,
        retry_suggestion: RetryStrategy = RetryStrategy.MANUAL,
        retry_count: int = 0,
        max_retries: int = 3,
        observations: Optional[List[str]] = None,
        metrics: Optional[Dict[str, Any]] = None,
    ) -> ReflectionRecord:
        """
        Record the outcome of a task execution.

        Args:
            context_id:  Execution context this task belongs to.
            task_id:     The task being reflected upon.
            outcome:     SUCCESS | FAILURE | PARTIAL | SKIPPED.
            confidence:  How confident we are in the outcome (0.0–1.0).
            agent_id:    Agent that ran the task (optional).
            error_message: Human-readable error (failure only).
            error_code:    Machine error code.
            retry_suggestion: How to retry if needed.
            retry_count:   How many retries have already occurred.
            max_retries:   Policy-defined retry limit.
            observations:  Free-form observation strings.
            metrics:       Structured execution metrics.

        Returns:
            The stored ReflectionRecord.
        """
        # Clamp confidence
        confidence = max(0.0, min(1.0, confidence))

        record = ReflectionRecord(
            context_id=context_id,
            task_id=task_id,
            agent_id=agent_id,
            outcome=outcome,
            confidence=confidence,
            error_message=error_message,
            error_code=error_code,
            retry_suggestion=retry_suggestion,
            retry_count=retry_count,
            max_retries=max_retries,
            observations=observations or [],
            metrics=metrics or {},
        )

        with self._rw_lock:
            if context_id not in self._store:
                self._store[context_id] = []
            self._store[context_id].append(record)

        logger.info(
            "Reflection recorded | context=%s task=%s outcome=%s confidence=%.2f",
            context_id, task_id, outcome, confidence
        )
        return record

    def record_from_task(
        self,
        task: PlanTask,
        context_id: str,
        outcome: ReflectionOutcome,
        confidence: float,
        **kwargs,
    ) -> ReflectionRecord:
        """Convenience wrapper that accepts a PlanTask directly."""
        return self.record(
            context_id=context_id,
            task_id=task.task_id,
            outcome=outcome,
            confidence=confidence,
            **kwargs,
        )

    # ------------------------------------------------------------------
    # Retrieval API
    # ------------------------------------------------------------------

    def get_records(
        self,
        context_id: str,
        outcome_filter: Optional[ReflectionOutcome] = None,
    ) -> List[ReflectionRecord]:
        """Retrieve all reflection records for a context, optionally filtered."""
        with self._rw_lock:
            records = self._store.get(context_id, [])
            if outcome_filter:
                records = [r for r in records if r.outcome == outcome_filter.value]
            return list(records)

    def get_record(self, reflection_id: str) -> Optional[ReflectionRecord]:
        """Find a record by its reflection_id across all contexts."""
        with self._rw_lock:
            for records in self._store.values():
                for r in records:
                    if r.reflection_id == reflection_id:
                        return r
        return None

    def summarise(self, context_id: str) -> ReflectionSummary:
        """
        Generate an aggregate summary for all task reflections in a context.
        """
        records = self.get_records(context_id)

        if not records:
            return ReflectionSummary(
                context_id=context_id,
                total_tasks=0,
                succeeded=0,
                failed=0,
                partial=0,
                skipped=0,
                average_confidence=0.0,
                overall_outcome=ReflectionOutcome.SKIPPED,
            )

        counts = {
            ReflectionOutcome.SUCCESS.value: 0,
            ReflectionOutcome.FAILURE.value: 0,
            ReflectionOutcome.PARTIAL.value: 0,
            ReflectionOutcome.SKIPPED.value: 0,
        }
        for r in records:
            counts[r.outcome] = counts.get(r.outcome, 0) + 1

        avg_confidence = sum(r.confidence for r in records) / len(records)

        # Determine overall outcome
        if counts[ReflectionOutcome.FAILURE.value] > 0:
            overall = ReflectionOutcome.FAILURE
        elif counts[ReflectionOutcome.PARTIAL.value] > 0:
            overall = ReflectionOutcome.PARTIAL
        elif counts[ReflectionOutcome.SUCCESS.value] == len(records):
            overall = ReflectionOutcome.SUCCESS
        else:
            overall = ReflectionOutcome.PARTIAL

        return ReflectionSummary(
            context_id=context_id,
            total_tasks=len(records),
            succeeded=counts[ReflectionOutcome.SUCCESS.value],
            failed=counts[ReflectionOutcome.FAILURE.value],
            partial=counts[ReflectionOutcome.PARTIAL.value],
            skipped=counts[ReflectionOutcome.SKIPPED.value],
            average_confidence=round(avg_confidence, 4),
            overall_outcome=overall,
            records=records,
        )

    def clear(self, context_id: str) -> None:
        """Remove all reflection records for a context (e.g., after archiving)."""
        with self._rw_lock:
            self._store.pop(context_id, None)
