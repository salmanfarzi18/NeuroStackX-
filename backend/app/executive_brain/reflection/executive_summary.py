"""
Executive Summary Generator - Sprint 4
Creates a high-level briefing for the entire reflection process.
"""
from typing import Dict, Any, List
import logging

logger = logging.getLogger("executive_brain.executive_summary")

class ExecutiveSummaryGenerator:
    """Generates the final executive brief."""

    @classmethod
    def generate(cls, expl: Dict[str, Any], conf: Dict[str, Any], risks: List[Dict[str, Any]]) -> str:
        """
        Creates a markdown formatted executive summary.
        """
        confidence_pct = conf.get('overall_confidence', 0.0) * 100
        risk_level = conf.get('risk_level', 'UNKNOWN')
        
        highest_risk = "None"
        if risks:
            # Sort by severity intuitively
            severity_map = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1}
            sorted_risks = sorted(risks, key=lambda x: severity_map.get(x.get("severity", "LOW"), 0), reverse=True)
            highest_risk = f"{sorted_risks[0]['category']} ({sorted_risks[0]['severity']})"

        summary = f"""# Executive Decision Brief

**Recommended Action**: Proceed with primary execution plan.
**Confidence Level**: {confidence_pct:.1f}%
**Primary Risk Factor**: {highest_risk}
**Overall Risk Level**: {risk_level}

## Reasoning
{expl.get('reasoning', 'No reasoning provided.')}

## Evidence
{expl.get('evidence_used', 'No evidence provided.')}

## Trade-offs
{expl.get('trade_offs', 'None.')}

**Status**: Ready for Human Approval.
"""
        return summary
