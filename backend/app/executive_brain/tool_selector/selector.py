"""
Tool Selection Engine – Sprint 2
Selects the best registered tool for a task based on capability scoring.
"""
from __future__ import annotations
import logging
from typing import Any, Dict, List, Optional, Tuple

from ..tool_registry import ToolRegistry
from ..agent_selector.selector import SelectionResult, CAPABILITY_ALIASES


logger = logging.getLogger("executive_brain.tool_selector")

# Tool capability aliases
TOOL_CAPABILITY_ALIASES: Dict[str, List[str]] = {
    "database": ["database", "read", "write", "query", "orm"],
    "yolo_vision": ["vision", "object_detection", "yolo"],
    "ocr": ["ocr", "text_extraction", "barcode", "qr"],
    "llm": ["llm", "nlp", "text_generation", "reasoning"],
    "rag": ["rag", "retrieval", "grounding", "search"],
    "reporting": ["reporting", "pdf", "excel", "export"],
    "scheduler": ["scheduler", "cron", "background_task"],
    "iot_hal": ["iot_hal", "sensor", "temperature", "humidity"],
    "shared_memory": ["shared_memory", "memory", "cache"],
    "websocket": ["websocket", "realtime", "streaming"],
}


class ToolSelector:
    """
    Selects the most appropriate tool for a task.
    Mirrors AgentSelector's scoring approach.
    """

    def __init__(self) -> None:
        self._registry = ToolRegistry.instance()

    def select(
        self,
        required_capability: Optional[str],
    ) -> SelectionResult:
        """
        Select the best tool for the given capability.

        Args:
            required_capability: Capability string (e.g. "database", "ocr")

        Returns:
            SelectionResult with selected tool and rationale.
        """
        if not required_capability:
            return SelectionResult(
                selected_id=None,
                selected_name=None,
                capability_requested=None,
                score=0.0,
                rationale="No tool capability requirement specified.",
                candidates=[],
            )

        all_tools = self._registry.list_all(available_only=True)
        # Expand aliases
        direct = required_capability.lower()
        aliases = TOOL_CAPABILITY_ALIASES.get(direct, [direct])

        scored: List[Tuple[float, str, str]] = []
        candidates = []

        for tool in all_tools:
            score = 0.0
            tool_caps_lower = {c.lower() for c in tool.capabilities}

            if direct in tool_caps_lower:
                score += 2.0
            for alias in aliases:
                if alias.lower() in tool_caps_lower:
                    score += 1.0

            if score > 0:
                scored.append((score, tool.tool_id, tool.name))
                candidates.append({
                    "tool_id": tool.tool_id,
                    "name": tool.name,
                    "score": score,
                    "capabilities": sorted(tool.capabilities),
                    "requires_credentials": tool.requires_credentials,
                })

        if not scored:
            return SelectionResult(
                selected_id=None,
                selected_name=None,
                capability_requested=required_capability,
                score=0.0,
                rationale=f"No available tool found with capability '{required_capability}'.",
                candidates=[],
            )

        scored.sort(key=lambda x: (-x[0], x[1]))
        best_score, best_id, best_name = scored[0]

        rationale = (
            f"Selected '{best_name}' (score={best_score:.1f}) for capability "
            f"'{required_capability}'. Evaluated {len(all_tools)} tools, "
            f"{len(scored)} matched."
        )
        logger.info("Tool selected | tool=%s cap=%s score=%.1f", best_id, required_capability, best_score)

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
        Run tool selection for a list of task dicts.
        Returns tasks with 'assigned_tool' and 'tool_selection' populated.
        """
        result = []
        for task in tasks:
            cap = task.get("required_tool_capability")
            sel = self.select(cap)
            task = dict(task)
            task["assigned_tool"] = sel.selected_id
            task["tool_selection"] = sel.to_dict()
            result.append(task)
        return result
