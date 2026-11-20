"""
Sprint 2 Planner Engine
Converts a classified business goal into a full multi-mode execution plan.
Modes: sequential, parallel, conditional, dependent.
"""
from __future__ import annotations
import uuid
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from ..classification.classifier import EnhancedGoalClassifier, BusinessCategory, BusinessPriority
from .plan_templates import PLAN_TEMPLATES, EFFORT_SECONDS

logger = logging.getLogger("executive_brain.planner")

# Priority → task priority string
_PRIORITY_MAP = {
    BusinessPriority.CRITICAL: "critical",
    BusinessPriority.HIGH: "high",
    BusinessPriority.MEDIUM: "medium",
    BusinessPriority.LOW: "low",
}


class PlanTask2:
    """Sprint 2 in-memory task representation."""

    def __init__(
        self,
        task_id: str,
        plan_id: str,
        goal_id: str,
        title: str,
        description: str,
        priority: str,
        execution_mode: str,
        order_index: int,
        dependencies: List[str],   # list of task_ids
        required_agent_capability: Optional[str],
        required_tool_capability: Optional[str],
        estimated_duration_seconds: int,
        parallel_group: Optional[str],
        condition: Optional[str],
        tags: List[str],
    ) -> None:
        self.task_id = task_id
        self.plan_id = plan_id
        self.goal_id = goal_id
        self.title = title
        self.description = description
        self.priority = priority
        self.execution_mode = execution_mode
        self.order_index = order_index
        self.dependencies = dependencies         # task_ids of prerequisite tasks
        self.required_agent_capability = required_agent_capability
        self.required_tool_capability = required_tool_capability
        self.estimated_duration_seconds = estimated_duration_seconds
        self.parallel_group = parallel_group
        self.condition = condition
        self.tags = tags
        self.status = "queued"
        self.assigned_agent: Optional[str] = None
        self.assigned_tool: Optional[str] = None
        self.created_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "plan_id": self.plan_id,
            "goal_id": self.goal_id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "execution_mode": self.execution_mode,
            "order_index": self.order_index,
            "dependencies": self.dependencies,
            "required_agent_capability": self.required_agent_capability,
            "required_tool_capability": self.required_tool_capability,
            "estimated_duration_seconds": self.estimated_duration_seconds,
            "parallel_group": self.parallel_group,
            "condition": self.condition,
            "tags": self.tags,
            "status": self.status,
            "assigned_agent": self.assigned_agent,
            "assigned_tool": self.assigned_tool,
        }


class ExecutionPlan2:
    """Sprint 2 in-memory execution plan."""

    def __init__(
        self,
        plan_id: str,
        goal_id: str,
        goal_text: str,
        category: str,
        priority: str,
        business_value: str,
        urgency_hours: float,
        risk_level: str,
        expected_outcome: str,
        tasks: List[PlanTask2],
    ) -> None:
        self.plan_id = plan_id
        self.goal_id = goal_id
        self.goal_text = goal_text
        self.category = category
        self.priority = priority
        self.business_value = business_value
        self.urgency_hours = urgency_hours
        self.risk_level = risk_level
        self.expected_outcome = expected_outcome
        self.tasks = tasks
        self.status = "ready"
        self.total_tasks = len(tasks)
        # Parallel tasks reduce total time; we estimate the critical path
        self.estimated_total_seconds = self._estimate_duration()
        self.created_at = datetime.utcnow()
        self.validation_passed: bool = True
        self.validation_issues: List[str] = []

    def _estimate_duration(self) -> int:
        """Estimate critical path duration in seconds."""
        if not self.tasks:
            return 0
        # Simplistic: sequential tasks sum + max of parallel groups
        par_groups: Dict[str, int] = {}
        total = 0
        for t in self.tasks:
            if t.parallel_group and t.execution_mode in ("parallel", "par"):
                g = t.parallel_group
                par_groups[g] = max(par_groups.get(g, 0), t.estimated_duration_seconds)
            elif t.execution_mode not in ("parallel", "par"):
                total += t.estimated_duration_seconds
        total += sum(par_groups.values())
        return total

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "goal_id": self.goal_id,
            "goal_text": self.goal_text,
            "category": self.category,
            "priority": self.priority,
            "business_value": self.business_value,
            "urgency_hours": self.urgency_hours,
            "risk_level": self.risk_level,
            "expected_outcome": self.expected_outcome,
            "status": self.status,
            "total_tasks": self.total_tasks,
            "estimated_total_seconds": self.estimated_total_seconds,
            "validation_passed": self.validation_passed,
            "validation_issues": self.validation_issues,
            "tasks": [t.to_dict() for t in self.tasks],
            "created_at": self.created_at.isoformat(),
        }


class PlannerEngine:
    """
    Sprint 2 Planner Engine.

    Input: goal text (str)
    Output: ExecutionPlan2 with full task list

    Usage:
        engine = PlannerEngine()
        plan = engine.plan("Reduce expiry")
    """

    def __init__(self) -> None:
        self.classifier = EnhancedGoalClassifier()

    def plan(
        self,
        goal_text: str,
        goal_id: Optional[str] = None,
        requested_by: str = "system",
        extra_tags: Optional[List[str]] = None,
    ) -> ExecutionPlan2:
        """
        Classify a goal and produce a full multi-mode execution plan.

        Args:
            goal_text:   Free-form business goal description.
            goal_id:     Optional pre-assigned UUID; generated if not supplied.
            requested_by: Identifier of the requesting user/system.
            extra_tags:  Additional tags to attach to tasks.

        Returns:
            ExecutionPlan2 with tasks wired with dependencies and mode.
        """
        if len(goal_text.strip()) < 5:
            raise ValueError("Goal text must be at least 5 characters.")

        gid = goal_id or str(uuid.uuid4())
        plan_id = str(uuid.uuid4())

        # Classify
        meta = EnhancedGoalClassifier.classify(goal_text)
        category = meta["category"]
        priority_str = meta["priority"]

        logger.info(
            "Planning | goal_id=%s category=%s priority=%s",
            gid, category, priority_str
        )

        # Get template
        templates = PLAN_TEMPLATES.get(category, PLAN_TEMPLATES[BusinessCategory.UNKNOWN])

        # Build title → task_id map (for dependency wiring)
        title_to_id: Dict[str, str] = {}
        for tmpl in templates:
            title_to_id[tmpl["title"]] = str(uuid.uuid4())

        # Build tasks
        tasks: List[PlanTask2] = []
        base_tags = [category] + (extra_tags or [])

        for idx, tmpl in enumerate(templates):
            tid = title_to_id[tmpl["title"]]
            dep_ids = [title_to_id[dep] for dep in tmpl.get("depends_on", []) if dep in title_to_id]
            effort_secs = EFFORT_SECONDS.get(tmpl.get("effort", "medium"), 60)

            task = PlanTask2(
                task_id=tid,
                plan_id=plan_id,
                goal_id=gid,
                title=tmpl["title"],
                description=tmpl["description"],
                priority=priority_str,
                execution_mode=tmpl.get("mode", "sequential"),
                order_index=idx,
                dependencies=dep_ids,
                required_agent_capability=tmpl.get("agent"),
                required_tool_capability=tmpl.get("tool"),
                estimated_duration_seconds=effort_secs,
                parallel_group=tmpl.get("parallel_group"),
                condition=tmpl.get("condition"),
                tags=base_tags.copy(),
            )
            tasks.append(task)

        plan = ExecutionPlan2(
            plan_id=plan_id,
            goal_id=gid,
            goal_text=goal_text,
            category=category,
            priority=priority_str,
            business_value=meta["business_value"],
            urgency_hours=meta["urgency_hours"],
            risk_level=meta["risk_level"],
            expected_outcome=meta["expected_outcome"],
            tasks=tasks,
        )

        logger.info(
            "Plan created | plan_id=%s tasks=%d estimated=%ds",
            plan_id, len(tasks), plan.estimated_total_seconds
        )
        return plan
