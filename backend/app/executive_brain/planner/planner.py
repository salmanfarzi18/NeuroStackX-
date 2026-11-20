"""
Planner
Converts a classified goal into an ordered execution plan with dependent tasks.
"""
from __future__ import annotations
import logging
from typing import List, Dict, Any, Optional

from ..schemas.goal_schemas import GoalClassified, GoalCategory, GoalPriority
from ..schemas.plan_schemas import (
    ExecutionPlan, PlanTask, TaskDependency,
    PlanStatus, TaskPriority, EffortLevel
)

logger = logging.getLogger("executive_brain.planner")


# ---------------------------------------------------------------------------
# Domain-specific plan templates
# Templates define ordered task blueprints per category.
# Each entry: (title, description, effort, agent_capability, tool_capability)
# ---------------------------------------------------------------------------
_PLAN_TEMPLATES: Dict[str, List[Dict[str, Any]]] = {
    "inventory": [
        {"title": "Load inventory snapshot",
         "description": "Retrieve current stock levels from the database.",
         "effort": EffortLevel.SMALL, "agent": "inventory", "tool": "database"},
        {"title": "Analyse stock health",
         "description": "Identify slow-moving, fast-moving, and overstock items.",
         "effort": EffortLevel.MEDIUM, "agent": "inventory", "tool": "database"},
        {"title": "Generate inventory recommendations",
         "description": "Produce reorder and clearance recommendations.",
         "effort": EffortLevel.MEDIUM, "agent": "inventory", "tool": "database"},
        {"title": "Persist results to shared memory",
         "description": "Write recommendations to the shared memory store.",
         "effort": EffortLevel.TRIVIAL, "agent": "inventory", "tool": "database"},
    ],
    "vision": [
        {"title": "Capture or load image",
         "description": "Acquire image from camera or upload.",
         "effort": EffortLevel.SMALL, "agent": "vision", "tool": "camera"},
        {"title": "Run YOLO detection",
         "description": "Detect objects and bounding boxes using YOLO model.",
         "effort": EffortLevel.MEDIUM, "agent": "vision", "tool": "yolo_vision"},
        {"title": "OCR label extraction",
         "description": "Extract text labels from detected regions.",
         "effort": EffortLevel.SMALL, "agent": "vision", "tool": "ocr"},
        {"title": "Persist detection results",
         "description": "Store detection results in the database.",
         "effort": EffortLevel.TRIVIAL, "agent": "vision", "tool": "database"},
    ],
    "prediction": [
        {"title": "Load historical data",
         "description": "Fetch historical sales and inventory data.",
         "effort": EffortLevel.SMALL, "agent": "prediction", "tool": "database"},
        {"title": "Run demand forecast",
         "description": "Apply ML models to produce demand predictions.",
         "effort": EffortLevel.LARGE, "agent": "prediction", "tool": "database"},
        {"title": "Evaluate confidence",
         "description": "Score prediction confidence and risk level.",
         "effort": EffortLevel.SMALL, "agent": "prediction", "tool": None},
        {"title": "Store forecast results",
         "description": "Persist forecasts to the prediction store.",
         "effort": EffortLevel.TRIVIAL, "agent": "prediction", "tool": "database"},
    ],
    "iot": [
        {"title": "Query IoT device status",
         "description": "Poll all registered IoT devices for current readings.",
         "effort": EffortLevel.SMALL, "agent": "iot", "tool": "iot_hal"},
        {"title": "Evaluate sensor thresholds",
         "description": "Compare readings against defined alert thresholds.",
         "effort": EffortLevel.SMALL, "agent": "iot", "tool": None},
        {"title": "Trigger alerts if thresholds breached",
         "description": "Emit alerts for any out-of-range sensor readings.",
         "effort": EffortLevel.TRIVIAL, "agent": "iot", "tool": "iot_hal"},
    ],
    "business_intelligence": [
        {"title": "Aggregate KPI data",
         "description": "Collect KPIs from all relevant data sources.",
         "effort": EffortLevel.MEDIUM, "agent": "business_intelligence", "tool": "database"},
        {"title": "Run analytics pipeline",
         "description": "Process and transform raw KPI data.",
         "effort": EffortLevel.LARGE, "agent": "business_intelligence", "tool": "database"},
        {"title": "Generate BI report",
         "description": "Produce formatted reports and dashboards.",
         "effort": EffortLevel.MEDIUM, "agent": "business_intelligence", "tool": "reporting"},
    ],
    "demand": [
        {"title": "Load demand history",
         "description": "Fetch product sales and demand history.",
         "effort": EffortLevel.SMALL, "agent": "demand", "tool": "database"},
        {"title": "Analyse demand patterns",
         "description": "Identify seasonality, velocity, and trend signals.",
         "effort": EffortLevel.MEDIUM, "agent": "demand", "tool": "database"},
        {"title": "Produce demand report",
         "description": "Summarise demand insights.",
         "effort": EffortLevel.SMALL, "agent": "demand", "tool": "reporting"},
    ],
    "risk": [
        {"title": "Identify risk factors",
         "description": "Scan inventory for expiry, shortage, and excess risks.",
         "effort": EffortLevel.MEDIUM, "agent": "risk", "tool": "database"},
        {"title": "Score and rank risks",
         "description": "Prioritise risks by severity and likelihood.",
         "effort": EffortLevel.SMALL, "agent": "risk", "tool": None},
        {"title": "Generate risk report",
         "description": "Produce a ranked risk report for review.",
         "effort": EffortLevel.SMALL, "agent": "risk", "tool": "reporting"},
    ],
    "cost": [
        {"title": "Load cost data",
         "description": "Retrieve pricing, expenses, and budget data.",
         "effort": EffortLevel.SMALL, "agent": "cost", "tool": "database"},
        {"title": "Analyse cost drivers",
         "description": "Identify largest cost centres and inefficiencies.",
         "effort": EffortLevel.MEDIUM, "agent": "cost", "tool": "database"},
        {"title": "Generate cost optimisation report",
         "description": "Produce actionable cost reduction recommendations.",
         "effort": EffortLevel.SMALL, "agent": "cost", "tool": "reporting"},
    ],
    "procurement": [
        {"title": "Identify procurement needs",
         "description": "Determine which SKUs need replenishment.",
         "effort": EffortLevel.SMALL, "agent": "procurement", "tool": "database"},
        {"title": "Evaluate supplier options",
         "description": "Compare suppliers by lead time, price, and reliability.",
         "effort": EffortLevel.MEDIUM, "agent": "procurement", "tool": "database"},
        {"title": "Generate purchase orders",
         "description": "Draft purchase order recommendations.",
         "effort": EffortLevel.MEDIUM, "agent": "procurement", "tool": "database"},
    ],
    "multi_domain": [
        {"title": "Decompose multi-domain goal",
         "description": "Split this goal into domain-specific sub-goals.",
         "effort": EffortLevel.SMALL, "agent": None, "tool": None},
        {"title": "Execute domain agents in parallel",
         "description": "Fan out to relevant domain agents.",
         "effort": EffortLevel.LARGE, "agent": None, "tool": None},
        {"title": "Aggregate cross-domain results",
         "description": "Merge results from all domain agents.",
         "effort": EffortLevel.MEDIUM, "agent": None, "tool": None},
    ],
    "unknown": [
        {"title": "Analyse goal intent",
         "description": "Determine the correct domain for this goal.",
         "effort": EffortLevel.SMALL, "agent": None, "tool": None},
        {"title": "Request human clarification",
         "description": "Flag goal for human operator review.",
         "effort": EffortLevel.TRIVIAL, "agent": None, "tool": None},
    ],
}

_EFFORT_SECONDS: Dict[str, int] = {
    EffortLevel.TRIVIAL: 3,
    EffortLevel.SMALL: 15,
    EffortLevel.MEDIUM: 60,
    EffortLevel.LARGE: 300,
    EffortLevel.EXTRA_LARGE: 900,
}


class Planner:
    """
    Converts a classified goal into an executable plan with ordered tasks.

    The Planner does NOT invoke agents or tools. It produces a declarative
    plan that the Execution Engine (Sprint 2) will enact.
    """

    def __init__(self) -> None:
        logger.info("Planner initialised.")

    def create_plan(self, classified_goal: GoalClassified) -> ExecutionPlan:
        """
        Build an ExecutionPlan from a GoalClassified object.

        Args:
            classified_goal: A GoalClassified produced by GoalEngine.

        Returns:
            ExecutionPlan with ordered PlanTask list and dependency links.
        """
        category_key = classified_goal.category  # already str via use_enum_values
        template = _PLAN_TEMPLATES.get(category_key, _PLAN_TEMPLATES["unknown"])

        plan_id = ExecutionPlan.__fields__["plan_id"].default_factory()  # type: ignore
        tasks: List[PlanTask] = []
        prev_task_id: Optional[str] = None

        for idx, step in enumerate(template):
            effort: EffortLevel = step["effort"]
            effort_value = effort.value if hasattr(effort, "value") else effort
            task_priority = self._map_priority(classified_goal.priority)

            task = PlanTask(
                plan_id=plan_id,
                title=step["title"],
                description=step["description"],
                priority=task_priority,
                estimated_effort=effort_value,
                estimated_effort_seconds=_EFFORT_SECONDS.get(effort_value, 60),
                required_agent_capability=step.get("agent"),
                required_tool_capability=step.get("tool"),
                order_index=idx,
                dependencies=[
                    TaskDependency(depends_on_task_id=prev_task_id)
                ] if prev_task_id else [],
                tags=[category_key],
            )
            tasks.append(task)
            prev_task_id = task.task_id

        total_seconds = sum(
            t.estimated_effort_seconds or 0 for t in tasks
        )

        plan = ExecutionPlan(
            plan_id=plan_id,
            goal_id=classified_goal.goal_id,
            title=f"Plan: {classified_goal.goal_text[:80]}",
            description=(
                f"Auto-generated plan for {category_key} goal "
                f"(priority: {classified_goal.priority})."
            ),
            status=PlanStatus.READY,
            tasks=tasks,
            total_tasks=len(tasks),
            estimated_total_seconds=total_seconds,
        )

        logger.info(
            "Plan created | plan_id=%s goal_id=%s tasks=%d est_seconds=%d",
            plan.plan_id, classified_goal.goal_id, len(tasks), total_seconds
        )
        return plan

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _map_priority(goal_priority: str) -> TaskPriority:
        """Map GoalPriority string to TaskPriority."""
        mapping = {
            "critical": TaskPriority.CRITICAL,
            "high": TaskPriority.HIGH,
            "medium": TaskPriority.MEDIUM,
            "low": TaskPriority.LOW,
        }
        return mapping.get(str(goal_priority).lower(), TaskPriority.MEDIUM)
