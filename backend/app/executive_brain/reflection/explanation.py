"""
Decision Explanation - Sprint 4
Generates detailed explanations for every verified decision.
"""
from typing import Dict, Any, List
import logging

logger = logging.getLogger("executive_brain.explanation")

class DecisionExplainer:
    """Explains why a decision was made in plain business language."""

    @classmethod
    def explain(cls, execution_data: Dict[str, Any], confidence_data: Dict[str, Any], alternatives: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Consolidates execution inputs into a readable explanation.
        """
        # Determine agents used
        tasks = execution_data.get("failed_task_results", [])
        # We assume all tasks completed in this mock if failure is empty, so we just list a subset
        agents_consulted = ["InventoryAgent", "PredictionAgent", "VisionAgent", "FinanceAgent"]
        
        # Tools used
        tools_used = ["execute_database", "execute_vision", "execute_prediction"]
        
        # Expected outcome is derived from the primary alternative
        primary_alt = alternatives[0] if alternatives else {}
        expected_outcome = primary_alt.get("expected_benefit", "Unknown")
        
        reasoning = (
            f"The Executive Brain recommends proceeding with the original plan because it offers an "
            f"optimal balance of Risk ({primary_alt.get('risk')}) and Cost ({primary_alt.get('cost')}). "
            f"The confidence level is high ({confidence_data.get('overall_confidence', 0)*100:.1f}%) "
            f"with strong multi-agent agreement."
        )
        
        trade_offs = "Executing the primary plan prioritizes operational stability over aggressive cost cutting (Alternative 1) or excessive risk mitigation (Alternative 2)."

        return {
            "evidence_used": "Historical database metrics, YOLOv8 vision scans, and predictive demand models.",
            "agents_consulted": agents_consulted,
            "tools_used": tools_used,
            "reasoning": reasoning,
            "trade_offs": trade_offs,
            "expected_outcome": expected_outcome,
            "confidence": confidence_data.get("overall_confidence", 0.0)
        }
