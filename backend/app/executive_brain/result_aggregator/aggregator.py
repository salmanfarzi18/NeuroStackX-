"""
Result Aggregator - Sprint 3
Collects and merges JSON outputs from disparate agents into a unified ExecutionResult.
"""
import logging
from typing import Any, Dict, List

logger = logging.getLogger("executive_brain.result_aggregator")

class ResultAggregator:
    
    @staticmethod
    def aggregate(task_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Merge results from multiple tasks.
        Expects task_results to be a list of dicts:
        [
            {"task_id": "...", "agent": "inventory_agent", "status": "completed", "result": {...}},
            ...
        ]
        """
        aggregated = {
            "summary": "Execution completed successfully.",
            "total_tasks_executed": len(task_results),
            "agent_outputs": {},
            "key_metrics": {},
            "recommendations": []
        }
        
        for tr in task_results:
            agent = tr.get("agent", "unknown_agent")
            result_data = tr.get("result", {})
            
            # Group by agent
            if agent not in aggregated["agent_outputs"]:
                aggregated["agent_outputs"][agent] = []
            
            aggregated["agent_outputs"][agent].append(result_data)
            
            # Extract common structured fields if present
            if isinstance(result_data, dict):
                if "metrics" in result_data:
                    aggregated["key_metrics"].update(result_data["metrics"])
                if "recommendations" in result_data:
                    recs = result_data["recommendations"]
                    if isinstance(recs, list):
                        aggregated["recommendations"].extend(recs)
                    else:
                        aggregated["recommendations"].append(recs)
                        
        logger.info(f"Aggregated results from {len(task_results)} tasks.")
        return aggregated
