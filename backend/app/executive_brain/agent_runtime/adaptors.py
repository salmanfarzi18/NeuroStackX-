"""
Agent Runtime Adaptors - Sprint 3
Wrappers for legacy agents to conform to the new BaseAgentRuntime interface.
"""
import logging
from typing import Any, Dict, List

from .runtime import BaseAgentRuntime
from ..tool_manager.manager import SafeToolManager

logger = logging.getLogger("executive_brain.agent_adaptors")


class GenericAgentAdaptor(BaseAgentRuntime):
    """
    A generic adaptor for legacy agents. 
    In a full production environment, this would import the specific agent module 
    and translate the new `execute()` call into the legacy agent's run/chat method.
    """
    
    def __init__(self, agent_name: str, capabilities: List[str]):
        self._agent_name = agent_name
        self._capabilities = capabilities
        self._tool_manager = SafeToolManager()

    def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"[{self._agent_name}] Executing task: {task.get('title')}")
        
        # Simulated Safe Execution: If a tool is required, invoke it safely.
        tool_req = task.get("required_tool_capability")
        tool_output = None
        if tool_req:
            try:
                tools = self._tool_manager._registry.find_by_capability(tool_req)
                tool_id = tools[0].tool_id if tools else "database"
                tool_output = self._tool_manager.invoke_tool(
                    tool_id=tool_id, 
                    operation=f"execute_{tool_req}", 
                    parameters={"task": task.get("title")},
                    execution_id=context.get("execution_id", "sim"),
                    task_id=task.get("task_id", "sim")
                )
            except Exception as e:
                logger.error(f"[{self._agent_name}] Tool execution failed: {e}")
                return {"status": "failed", "error": str(e)}

        # Format standardized output
        return {
            "status": "completed",
            "message": f"Successfully processed by {self._agent_name}",
            "tool_output": tool_output,
            "metrics": {
                f"{self._agent_name}_confidence": 0.95
            },
            "recommendations": [
                f"Recommendation from {self._agent_name} based on '{task.get('title')}'"
            ]
        }

    def capabilities(self) -> List[str]:
        return self._capabilities

    def metadata(self) -> Dict[str, Any]:
        return {"name": self._agent_name, "type": "legacy_adaptor"}


# Specific Adaptors

class InventoryAgentAdaptor(GenericAgentAdaptor):
    def __init__(self):
        super().__init__("InventoryAgent", ["inventory", "stock", "reorder"])


class PredictionAgentAdaptor(GenericAgentAdaptor):
    def __init__(self):
        super().__init__("PredictionAgent", ["prediction", "forecast", "demand"])


class VisionAgentAdaptor(GenericAgentAdaptor):
    def __init__(self):
        super().__init__("VisionAgent", ["vision", "ocr", "yolo"])


class PromotionAgentAdaptor(GenericAgentAdaptor):
    def __init__(self):
        super().__init__("PromotionAgent", ["promotion", "discount", "marketing"])


class ExpiryAgentAdaptor(GenericAgentAdaptor):
    def __init__(self):
        super().__init__("ExpiryAgent", ["expiry", "risk"])


class FinanceAgentAdaptor(GenericAgentAdaptor):
    def __init__(self):
        super().__init__("FinanceAgent", ["finance", "cost", "budget"])


class BIAgentAdaptor(GenericAgentAdaptor):
    def __init__(self):
        super().__init__("BusinessIntelligenceAgent", ["business_intelligence", "reporting", "kpi"])


class DigitalTwinAgentAdaptor(GenericAgentAdaptor):
    def __init__(self):
        super().__init__("DigitalTwinAgent", ["simulation", "digital_twin"])


class IoTAgentAdaptor(GenericAgentAdaptor):
    def __init__(self):
        super().__init__("IoTAgent", ["iot", "sensor", "telemetry"])


# Factory to get adaptors
def get_adaptor(agent_name: str) -> BaseAgentRuntime:
    name_lower = agent_name.lower()
    if "inventory" in name_lower: return InventoryAgentAdaptor()
    if "predict" in name_lower or "demand" in name_lower: return PredictionAgentAdaptor()
    if "vision" in name_lower: return VisionAgentAdaptor()
    if "promotion" in name_lower: return PromotionAgentAdaptor()
    if "expiry" in name_lower: return ExpiryAgentAdaptor()
    if "finance" in name_lower or "cost" in name_lower: return FinanceAgentAdaptor()
    if "intelligence" in name_lower or "bi" in name_lower: return BIAgentAdaptor()
    if "twin" in name_lower: return DigitalTwinAgentAdaptor()
    if "iot" in name_lower or "sensor" in name_lower: return IoTAgentAdaptor()
    
    return GenericAgentAdaptor(agent_name, ["generic"])
