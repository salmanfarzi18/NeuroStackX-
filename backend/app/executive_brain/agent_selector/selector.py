"""
Agent Selection Engine – Sprint 2
Selects the best registered agent for a task based on capability scoring.
"""
from __future__ import annotations
import logging
from typing import Any, Dict, List, Optional, Tuple

from ..agent_registry import AgentRegistry

logger = logging.getLogger("executive_brain.agent_selector")


# Capability alias map: planner template capability → registry capability keywords
CAPABILITY_ALIASES: Dict[str, List[str]] = {
    "inventory": ["inventory", "reorder", "stock", "safety_stock"],
    "prediction": ["prediction", "forecast", "ml", "demand"],
    "vision": ["vision", "object_detection", "ocr", "yolo"],
    "risk": ["risk", "expiry_risk", "shortage_risk"],
    "cost": ["cost", "pricing", "budget"],
    "promotion": ["promotion", "marketing", "discount"],
    "procurement": ["procurement", "supplier", "purchase"],
    "business_intelligence": ["business_intelligence", "kpi", "reporting"],
    "orchestration": ["orchestration", "scheduling", "decision"],
    "slow_moving": ["slow_moving", "clearance"],
    "fast_moving": ["fast_moving", "replenishment"],
}


class SelectionResult:
    """Result of agent or tool selection."""

    def __init__(
        self,
        selected_id: Optional[str],
        selected_name: Optional[str],
        capability_requested: Optional[str],
        score: float,
        rationale: str,
        candidates: List[Dict[str, Any]],
    ) -> None:
        self.selected_id = selected_id
        self.selected_name = selected_name
        self.capability_requested = capability_requested
        self.score = score
        self.rationale = rationale
        self.candidates = candidates

    def to_dict(self) -> Dict[str, Any]:
        return {
            "selected_id": self.selected_id,
            "selected_name": self.selected_name,
            "capability_requested": self.capability_requested,
            "score": self.score,
            "rationale": self.rationale,
            "candidates": self.candidates,
        }


class AgentSelector:
    """
    Selects the most appropriate agent for a task.

    Scoring:
    - +2.0 for each direct capability match
    - +1.0 for each alias match
    - Best score wins; ties broken by agent_id sort
    """

    def __init__(self) -> None:
        self._registry = AgentRegistry.instance()

    def select(
        self,
        required_capability: Optional[str],
        task_priority: str = "medium",
    ) -> SelectionResult:
        """
        Select the best agent for the given capability.

        Args:
            required_capability: Capability string from plan template (e.g. "inventory")
            task_priority:       Task priority (influences tie-breaking)

        Returns:
            SelectionResult with selected agent and rationale.
        """
        if not required_capability:
            return SelectionResult(
                selected_id=None,
                selected_name=None,
                capability_requested=None,
                score=0.0,
                rationale="No capability requirement specified.",
                candidates=[],
            )

        all_agents = self._registry.list_all(active_only=True)
        aliases = CAPABILITY_ALIASES.get(required_capability, [required_capability])

        scored: List[Tuple[float, str, str]] = []  # (score, agent_id, name)
        candidates = []

        for agent in all_agents:
            score = 0.0
            agent_caps_lower = {c.lower() for c in agent.capabilities}

            # Direct match
            if required_capability.lower() in agent_caps_lower:
                score += 2.0

            # Alias matches
            for alias in aliases:
                if alias.lower() in agent_caps_lower:
                    score += 1.0

            if score > 0:
                scored.append((score, agent.agent_id, agent.name))
                candidates.append({
                    "agent_id": agent.agent_id,
                    "name": agent.name,
                    "score": score,
                    "capabilities": sorted(agent.capabilities),
                })

        if not scored:
            return SelectionResult(
                selected_id=None,
                selected_name=None,
                capability_requested=required_capability,
                score=0.0,
                rationale=f"No active agent found with capability '{required_capability}'.",
                candidates=[],
            )

        # Sort by score desc, then agent_id asc (deterministic tie-break)
        scored.sort(key=lambda x: (-x[0], x[1]))
        best_score, best_id, best_name = scored[0]

        rationale = (
            f"Selected '{best_name}' (score={best_score:.1f}) for capability "
            f"'{required_capability}'. Evaluated {len(all_agents)} agents, "
            f"{len(scored)} matched."
        )
        logger.info("Agent selected | agent=%s cap=%s score=%.1f", best_id, required_capability, best_score)

        return SelectionResult(
            selected_id=best_id,
            selected_name=best_name,
            capability_requested=required_capability,
            score=best_score,
            rationale=rationale,
            candidates=candidates,
        )

    def select_for_tasks(self, tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Run agent selection for a list of task dicts.
        Returns tasks with 'assigned_agent' and 'agent_selection' populated.
        """
        result = []
        for task in tasks:
            cap = task.get("required_agent_capability")
            sel = self.select(cap, task_priority=task.get("priority", "medium"))
            task = dict(task)
            task["assigned_agent"] = sel.selected_id
            task["agent_selection"] = sel.to_dict()
            result.append(task)
        return result
