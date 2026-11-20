"""
Execution Context Manager
Factory and lifecycle manager for ExecutionContext objects.
"""
from __future__ import annotations
import logging
import threading
from typing import Dict, Optional
from datetime import datetime

from ..schemas.context_schemas import (
    ExecutionContext, ContextStatus, HistoryEntry
)
from ..schemas.goal_schemas import GoalClassified
from ..schemas.plan_schemas import ExecutionPlan, PlanTask

logger = logging.getLogger("executive_brain.execution_context")


class ContextFactory:
    """
    Factory for creating and initialising ExecutionContext objects.
    """

    @staticmethod
    def create(
        goal: GoalClassified,
        plan: Optional[ExecutionPlan] = None,
    ) -> ExecutionContext:
        """
        Create a new ExecutionContext from a goal and optional plan.

        Args:
            goal: Classified goal driving this execution.
            plan: Optional execution plan; can be attached later.

        Returns:
            Fully initialised ExecutionContext.
        """
        tasks = plan.tasks if plan else []
        ctx = ExecutionContext(
            goal=goal,
            plan=plan,
            tasks=tasks,
            status=ContextStatus.CREATED,
        )
        ctx.add_history(
            event_type="context_created",
            actor="system",
            message=f"Execution context created for goal '{goal.goal_id}'.",
            payload={"goal_id": goal.goal_id, "category": goal.category},
        )
        if plan:
            ctx.status = ContextStatus.PLANNING
            ctx.add_history(
                event_type="plan_attached",
                actor="system",
                message=f"Plan '{plan.plan_id}' attached with {plan.total_tasks} tasks.",
                payload={"plan_id": plan.plan_id},
            )
        logger.info(
            "ExecutionContext created | context_id=%s goal_id=%s",
            ctx.context_id, goal.goal_id
        )
        return ctx


class ContextStore:
    """
    In-process store for active ExecutionContext objects.
    Thread-safe singleton.
    """

    _instance: Optional["ContextStore"] = None
    _lock: threading.Lock = threading.Lock()

    def __init__(self) -> None:
        self._contexts: Dict[str, ExecutionContext] = {}

    @classmethod
    def instance(cls) -> "ContextStore":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def save(self, ctx: ExecutionContext) -> None:
        self._contexts[ctx.context_id] = ctx
        logger.debug("Context saved | id=%s", ctx.context_id)

    def get(self, context_id: str) -> Optional[ExecutionContext]:
        return self._contexts.get(context_id)

    def update_status(self, context_id: str, status: ContextStatus) -> bool:
        ctx = self._contexts.get(context_id)
        if ctx:
            ctx.status = status.value if hasattr(status, "value") else status
            ctx.updated_at = datetime.utcnow()
            ctx.add_history(
                event_type="status_changed",
                actor="system",
                message=f"Status updated to {status}.",
            )
            return True
        return False

    def list_all(self) -> list[ExecutionContext]:
        return list(self._contexts.values())

    def delete(self, context_id: str) -> bool:
        if context_id in self._contexts:
            del self._contexts[context_id]
            return True
        return False
