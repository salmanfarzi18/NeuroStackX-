"""
Execution Plan Visualizer – Sprint 2
Converts an ExecutionPlan2 + DependencyGraph into JSON and text representations.
"""
from __future__ import annotations
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("executive_brain.plan_visualizer")

# Mode color map for frontend rendering hints
MODE_COLORS = {
    "sequential": "#6366f1",   # Indigo
    "parallel": "#22c55e",     # Green
    "conditional": "#f59e0b",  # Amber
    "dependent": "#a855f7",    # Purple
}

PRIORITY_COLORS = {
    "critical": "#ef4444",
    "high": "#f97316",
    "medium": "#6366f1",
    "low": "#6b7280",
}


class PlanVisualizer:
    """
    Generates visual representations of execution plans.

    Output formats:
    - JSON graph (nodes + edges) suitable for SVG/canvas rendering
    - Human-readable text summary
    """

    @staticmethod
    def to_json(plan_dict: Dict[str, Any], graph_dict: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Build a complete JSON visualisation payload.

        Args:
            plan_dict:  ExecutionPlan2.to_dict()
            graph_dict: DependencyGraph.to_json() (optional, rebuilt from plan if None)

        Returns:
            JSON-serialisable dict with nodes, edges, metadata, and rendering hints.
        """
        tasks = plan_dict.get("tasks", [])
        task_map = {t["task_id"]: t for t in tasks}

        # Build nodes
        nodes = []
        for idx, task in enumerate(tasks):
            tid = task["task_id"]
            mode = task.get("execution_mode", "sequential")
            priority = task.get("priority", "medium")

            node = {
                "id": tid,
                "title": task["title"],
                "description": task.get("description", ""),
                "execution_mode": mode,
                "priority": priority,
                "order_index": task.get("order_index", idx),
                "parallel_group": task.get("parallel_group"),
                "condition": task.get("condition"),
                "assigned_agent": task.get("assigned_agent"),
                "assigned_tool": task.get("assigned_tool"),
                "estimated_duration_seconds": task.get("estimated_duration_seconds", 60),
                "status": task.get("status", "queued"),
                "color": MODE_COLORS.get(mode, "#6b7280"),
                "priority_color": PRIORITY_COLORS.get(priority, "#6b7280"),
            }
            nodes.append(node)

        # Build edges from dependency lists
        edges = []
        seen_edges = set()
        for task in tasks:
            tid = task["task_id"]
            for dep_id in task.get("dependencies", []):
                key = (dep_id, tid)
                if key not in seen_edges:
                    seen_edges.add(key)
                    mode = task.get("execution_mode", "sequential")
                    edges.append({
                        "from": dep_id,
                        "to": tid,
                        "type": mode,
                        "color": MODE_COLORS.get(mode, "#6b7280"),
                    })

        # Parallel groups
        par_groups: Dict[str, List[str]] = {}
        for task in tasks:
            pg = task.get("parallel_group")
            if pg:
                par_groups.setdefault(pg, []).append(task["task_id"])

        return {
            "plan_id": plan_dict.get("plan_id"),
            "goal_id": plan_dict.get("goal_id"),
            "goal_text": plan_dict.get("goal_text", ""),
            "category": plan_dict.get("category", ""),
            "priority": plan_dict.get("priority", "medium"),
            "business_value": plan_dict.get("business_value", "medium"),
            "urgency_hours": plan_dict.get("urgency_hours", 24.0),
            "risk_level": plan_dict.get("risk_level", "medium"),
            "expected_outcome": plan_dict.get("expected_outcome", ""),
            "estimated_total_seconds": plan_dict.get("estimated_total_seconds", 0),
            "total_tasks": len(tasks),
            "nodes": nodes,
            "edges": edges,
            "parallel_groups": par_groups,
            "mode_legend": MODE_COLORS,
            "priority_legend": PRIORITY_COLORS,
        }

    @staticmethod
    def to_summary(plan_dict: Dict[str, Any]) -> str:
        """
        Generate a human-readable text summary of the plan.

        Returns:
            Multi-line string suitable for display or logging.
        """
        lines = []
        lines.append("=" * 60)
        lines.append(f"EXECUTION PLAN – {plan_dict.get('plan_id', 'N/A')}")
        lines.append("=" * 60)
        lines.append(f"Goal      : {plan_dict.get('goal_text', '')}")
        lines.append(f"Category  : {plan_dict.get('category', '').upper()}")
        lines.append(f"Priority  : {plan_dict.get('priority', '').upper()}")
        lines.append(f"Business  : {plan_dict.get('business_value', '').upper()}")
        lines.append(f"Urgency   : {plan_dict.get('urgency_hours', 24)}h")
        lines.append(f"Risk      : {plan_dict.get('risk_level', '').upper()}")
        lines.append(f"Outcome   : {plan_dict.get('expected_outcome', '')}")
        lines.append(f"Tasks     : {plan_dict.get('total_tasks', 0)}")
        lines.append(f"Est. Time : {plan_dict.get('estimated_total_seconds', 0)}s")
        lines.append("-" * 60)

        tasks = plan_dict.get("tasks", [])
        for idx, task in enumerate(tasks):
            mode_sym = {
                "sequential": "→",
                "parallel": "∥",
                "conditional": "?",
                "dependent": "⤵",
            }.get(task.get("execution_mode", "sequential"), "→")

            deps = task.get("dependencies", [])
            dep_str = f" (deps: {len(deps)})" if deps else ""
            agent = task.get("assigned_agent") or task.get("required_agent_capability", "?")
            tool = task.get("assigned_tool") or task.get("required_tool_capability", "?")
            lines.append(
                f"  [{idx+1:02d}] {mode_sym} {task['title']}"
                f"{dep_str} | agent={agent} tool={tool}"
            )

        lines.append("=" * 60)
        return "\n".join(lines)

    @staticmethod
    def to_timeline(plan_dict: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Compute a simple timeline with start/end offsets per task.
        Parallel tasks share the same start offset.
        Returns list of {task_id, title, start_seconds, end_seconds, mode}
        """
        tasks = plan_dict.get("tasks", [])
        # task_id → end_seconds
        end_map: Dict[str, int] = {}
        timeline = []
        par_group_end: Dict[str, int] = {}

        for task in tasks:
            deps = task.get("dependencies", [])
            pg = task.get("parallel_group")
            mode = task.get("execution_mode", "sequential")
            dur = task.get("estimated_duration_seconds", 60)

            if deps:
                start = max(end_map.get(dep, 0) for dep in deps)
            else:
                start = 0

            if pg:
                # Parallel group starts at the same time
                if pg not in par_group_end:
                    par_group_end[pg] = start
                start = par_group_end.get(pg, start)

            end = start + dur
            end_map[task["task_id"]] = end
            if pg:
                par_group_end[pg] = max(par_group_end.get(pg, 0), end)

            timeline.append({
                "task_id": task["task_id"],
                "title": task["title"],
                "start_seconds": start,
                "end_seconds": end,
                "execution_mode": mode,
                "parallel_group": pg,
                "agent": task.get("assigned_agent"),
                "tool": task.get("assigned_tool"),
            })

        return timeline
