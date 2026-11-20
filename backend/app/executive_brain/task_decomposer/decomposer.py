"""
Task Decomposer
Breaks large PlanTasks into smaller executable sub-tasks with metadata.
"""
from __future__ import annotations
import logging
from typing import List, Dict, Any, Optional

from ..schemas.plan_schemas import (
    PlanTask, TaskDependency, TaskPriority, EffortLevel
)

logger = logging.getLogger("executive_brain.task_decomposer")


# ---------------------------------------------------------------------------
# Decomposition rules: effort → sub-task patterns
# ---------------------------------------------------------------------------
_DECOMPOSITION_RULES: Dict[str, List[Dict[str, Any]]] = {
    EffortLevel.LARGE: [
        {"suffix": "– Pre-validation", "fraction": 0.10,
         "description": "Validate inputs and preconditions before main execution."},
        {"suffix": "– Core execution", "fraction": 0.75,
         "description": "Run the primary processing logic."},
        {"suffix": "– Post-validation", "fraction": 0.10,
         "description": "Validate outputs and side-effects."},
        {"suffix": "– Result persistence", "fraction": 0.05,
         "description": "Persist results and update status."},
    ],
    EffortLevel.EXTRA_LARGE: [
        {"suffix": "– Resource allocation", "fraction": 0.05,
         "description": "Allocate compute and memory resources."},
        {"suffix": "– Data preparation", "fraction": 0.15,
         "description": "Load, clean, and prepare data for processing."},
        {"suffix": "– Primary computation", "fraction": 0.55,
         "description": "Execute the main computational workload."},
        {"suffix": "– Quality assurance", "fraction": 0.15,
         "description": "Validate output quality and consistency."},
        {"suffix": "– Finalisation", "fraction": 0.10,
         "description": "Persist results, emit events, and clean up."},
    ],
}


class TaskDecomposer:
    """
    Decomposes a single PlanTask into a list of smaller sub-tasks.

    Decomposition is applied only to LARGE and EXTRA_LARGE tasks.
    MEDIUM and smaller tasks are returned as-is (single-element list).
    Each sub-task inherits the parent's agent/tool capability requirements
    and gets a proportional effort estimate.
    """

    def __init__(self) -> None:
        logger.info("TaskDecomposer initialised.")

    def decompose(self, task: PlanTask) -> List[PlanTask]:
        """
        Break a task into sub-tasks.

        Args:
            task: The PlanTask to decompose.

        Returns:
            A list of PlanTask objects. For small/medium tasks this is
            [task] unchanged. For large tasks it is 3–5 sub-tasks.
        """
        effort = task.estimated_effort
        rules = _DECOMPOSITION_RULES.get(effort)

        if not rules:
            # No decomposition needed
            logger.debug(
                "Task '%s' (effort=%s) requires no decomposition.", task.title, effort
            )
            return [task]

        logger.info(
            "Decomposing task '%s' (effort=%s) into %d sub-tasks.",
            task.title, effort, len(rules)
        )

        sub_tasks: List[PlanTask] = []
        prev_id: Optional[str] = None
        base_seconds = task.estimated_effort_seconds or 60

        for idx, rule in enumerate(rules):
            sub_seconds = max(1, int(base_seconds * rule["fraction"]))
            sub_effort = self._seconds_to_effort(sub_seconds)

            dep = [TaskDependency(depends_on_task_id=prev_id)] if prev_id else []

            sub = PlanTask(
                plan_id=task.plan_id,
                title=f"{task.title} {rule['suffix']}",
                description=rule["description"],
                priority=task.priority,
                estimated_effort=sub_effort,
                estimated_effort_seconds=sub_seconds,
                required_agent_capability=task.required_agent_capability,
                required_tool_capability=task.required_tool_capability,
                dependencies=dep,
                tags=task.tags + ["decomposed"],
                order_index=task.order_index * 100 + idx,
                metadata={"parent_task_id": task.task_id},
            )
            sub_tasks.append(sub)
            prev_id = sub.task_id

        return sub_tasks

    def decompose_plan_tasks(self, tasks: List[PlanTask]) -> List[PlanTask]:
        """
        Decompose every task in a list, returning a flat list of all sub-tasks.
        Non-decomposable tasks pass through unchanged.
        """
        result: List[PlanTask] = []
        for task in tasks:
            result.extend(self.decompose(task))
        return result

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _seconds_to_effort(seconds: int) -> str:
        if seconds < 5:
            return EffortLevel.TRIVIAL
        elif seconds < 30:
            return EffortLevel.SMALL
        elif seconds < 120:
            return EffortLevel.MEDIUM
        elif seconds < 600:
            return EffortLevel.LARGE
        else:
            return EffortLevel.EXTRA_LARGE
