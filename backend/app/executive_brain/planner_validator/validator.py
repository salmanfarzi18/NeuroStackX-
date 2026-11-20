"""
Planner Validator – Sprint 2
Pre-flight validation before a plan is returned or persisted.
"""
from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..agent_selector import AgentSelector
from ..tool_selector import ToolSelector
from ..dependency_graph import DependencyGraph, CircularDependencyError
from ..classification.classifier import BusinessCategory

logger = logging.getLogger("executive_brain.planner_validator")


@dataclass
class ValidationIssue:
    check: str
    severity: str          # "error" | "warning"
    message: str
    task_id: Optional[str] = None
    task_title: Optional[str] = None


@dataclass
class ValidationReport:
    plan_id: str
    goal_id: str
    passed: bool
    issues: List[ValidationIssue] = field(default_factory=list)
    warnings: List[ValidationIssue] = field(default_factory=list)
    checks_run: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "goal_id": self.goal_id,
            "passed": self.passed,
            "issue_count": len(self.issues),
            "warning_count": len(self.warnings),
            "issues": [
                {
                    "check": i.check,
                    "severity": i.severity,
                    "message": i.message,
                    "task_id": i.task_id,
                    "task_title": i.task_title,
                }
                for i in self.issues
            ],
            "warnings": [
                {
                    "check": w.check,
                    "severity": w.severity,
                    "message": w.message,
                    "task_id": w.task_id,
                    "task_title": w.task_title,
                }
                for w in self.warnings
            ],
            "checks_run": self.checks_run,
        }


class PlannerValidator:
    """
    Validates an execution plan before it is returned.

    Checks:
    1. Invalid goal (rejected / unknown category)
    2. Missing agents (no active agent for required capability)
    3. Missing tools (no available tool for required capability)
    4. Circular dependencies
    5. Invalid policies (confidence < escalation threshold without human flag)
    """

    def __init__(self) -> None:
        self._agent_selector = AgentSelector()
        self._tool_selector = ToolSelector()

    def validate(
        self,
        plan_dict: Dict[str, Any],
        classified_meta: Optional[Dict[str, Any]] = None,
    ) -> ValidationReport:
        """
        Run all validation checks against the plan.

        Args:
            plan_dict:        ExecutionPlan2.to_dict()
            classified_meta:  Optional dict with category, confidence, etc.

        Returns:
            ValidationReport
        """
        plan_id = plan_dict.get("plan_id", "unknown")
        goal_id = plan_dict.get("goal_id", "unknown")
        tasks = plan_dict.get("tasks", [])

        issues: List[ValidationIssue] = []
        warnings: List[ValidationIssue] = []
        checks_run: List[str] = []

        # ----------------------------------------------------------------
        # Check 1: Invalid goal
        # ----------------------------------------------------------------
        checks_run.append("invalid_goal")
        category = plan_dict.get("category", BusinessCategory.UNKNOWN)
        confidence = classified_meta.get("confidence", 1.0) if classified_meta else 1.0

        if category == BusinessCategory.UNKNOWN:
            warnings.append(ValidationIssue(
                check="invalid_goal",
                severity="warning",
                message=(
                    "Goal classified as UNKNOWN domain. The plan may be incomplete "
                    "or inaccurate. Consider rephrasing the goal."
                ),
            ))

        if confidence < 0.1 and category != BusinessCategory.UNKNOWN:
            warnings.append(ValidationIssue(
                check="invalid_goal",
                severity="warning",
                message=f"Low classification confidence ({confidence:.2f}). Review goal text.",
            ))

        # ----------------------------------------------------------------
        # Check 2: Missing agents
        # ----------------------------------------------------------------
        checks_run.append("missing_agents")
        for task in tasks:
            cap = task.get("required_agent_capability")
            if not cap:
                continue
            sel = self._agent_selector.select(cap)
            if not sel.selected_id:
                issues.append(ValidationIssue(
                    check="missing_agents",
                    severity="error",
                    message=f"No active agent found for capability '{cap}'.",
                    task_id=task.get("task_id"),
                    task_title=task.get("title"),
                ))

        # ----------------------------------------------------------------
        # Check 3: Missing tools
        # ----------------------------------------------------------------
        checks_run.append("missing_tools")
        for task in tasks:
            cap = task.get("required_tool_capability")
            if not cap:
                continue
            sel = self._tool_selector.select(cap)
            if not sel.selected_id:
                issues.append(ValidationIssue(
                    check="missing_tools",
                    severity="error",
                    message=f"No available tool found for capability '{cap}'.",
                    task_id=task.get("task_id"),
                    task_title=task.get("title"),
                ))

        # ----------------------------------------------------------------
        # Check 4: Circular dependencies
        # ----------------------------------------------------------------
        checks_run.append("circular_dependencies")
        if tasks:
            graph = DependencyGraph()
            graph.add_nodes_from_tasks(tasks)
            graph_issues = graph.validate()
            for gi in graph_issues:
                issues.append(ValidationIssue(
                    check="circular_dependencies",
                    severity="error",
                    message=gi,
                ))

        # ----------------------------------------------------------------
        # Check 5: Policy – escalation threshold
        # ----------------------------------------------------------------
        checks_run.append("invalid_policies")
        risk_level = plan_dict.get("risk_level", "medium")
        urgency_h = float(plan_dict.get("urgency_hours", 24.0))

        if risk_level == "high" and urgency_h <= 2.0:
            warnings.append(ValidationIssue(
                check="invalid_policies",
                severity="warning",
                message=(
                    f"High-risk goal with urgency {urgency_h}h — escalation to human "
                    "review recommended before execution."
                ),
            ))

        passed = len(issues) == 0
        report = ValidationReport(
            plan_id=plan_id,
            goal_id=goal_id,
            passed=passed,
            issues=issues,
            warnings=warnings,
            checks_run=checks_run,
        )

        level = "PASSED" if passed else "FAILED"
        logger.info(
            "Validation %s | plan=%s issues=%d warnings=%d",
            level, plan_id, len(issues), len(warnings)
        )
        return report
