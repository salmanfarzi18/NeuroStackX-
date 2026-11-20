"""
Tool Manager & Safe Execution Engine - Sprint 3
Provides safe invocation of tools by enforcing READ-ONLY constraints when Safe Mode is enabled.
"""
import logging
from typing import Any, Dict

from ..tool_registry import ToolRegistry
from ..event_bus_integration import EBEventBus

logger = logging.getLogger("executive_brain.tool_manager")

# Whitelist of operations and capabilities considered safe
SAFE_CAPABILITIES = {
    "database", "read", "query", "orm_read", 
    "vision", "object_detection", "yolo", "ocr", "text_extraction", "barcode", "qr",
    "llm", "nlp", "text_generation", "reasoning", "rag", "retrieval", "grounding", "search",
    "reporting", "pdf", "excel", "export",
    "scheduler", "cron",
    "iot_hal", "sensor", "temperature", "humidity",
    "shared_memory", "memory", "cache",
    "websocket", "realtime", "streaming",
    "prediction", "forecast", "demand",
    "business_intelligence", "kpi"
}

# Blacklist of destructive keywords in operations
UNSAFE_KEYWORDS = [
    "write", "update", "delete", "insert", "modify", "create", 
    "purchase", "transaction", "trigger", "post", "put", "patch", "remove"
]


class UnsafeExecutionError(Exception):
    """Raised when an execution violates Safe Mode constraints."""
    pass


class SafeToolManager:
    """
    Wraps tool invocations. In Safe Mode (default), it strictly prevents any state modification.
    """
    
    def __init__(self, safe_mode: bool = True):
        self._safe_mode = safe_mode
        self._registry = ToolRegistry.instance()

    def invoke_tool(self, tool_id: str, operation: str, parameters: Dict[str, Any], execution_id: str, task_id: str) -> Any:
        """
        Safely invokes a registered tool.
        """
        tool = self._registry.get(tool_id)
        if not tool:
            raise ValueError(f"Tool {tool_id} not found in registry.")

        if self._safe_mode:
            self._validate_safe_mode(tool_id, operation, tool.capabilities, execution_id, task_id)

        logger.info(f"Invoking tool {tool_id} ({operation}) | safe_mode={self._safe_mode}")
        
        # In a real environment, this would call the actual tool implementation via a dynamic dispatcher.
        # For Sprint 3 runtime simulation, we'll return a mocked successful response.
        return self._mock_execute(tool_id, operation, parameters)

    def _validate_safe_mode(self, tool_id: str, operation: str, capabilities: list, execution_id: str, task_id: str) -> None:
        """
        Ensures the operation is safe to run.
        """
        op_lower = operation.lower()
        
        # Check against unsafe keywords
        for keyword in UNSAFE_KEYWORDS:
            if keyword in op_lower:
                self._block_execution(
                    execution_id, task_id, 
                    f"Tool {tool_id} operation '{operation}' contains unsafe keyword '{keyword}'."
                )

        # Check if the tool capabilities match safe capabilities
        # (A tool might be generally safe, but we also rely on the keyword check)
        tool_caps = {c.lower() for c in capabilities}
        if not tool_caps.intersection(SAFE_CAPABILITIES):
            logger.warning(f"Tool {tool_id} does not explicitly declare safe capabilities, but proceeding under keyword constraints.")
            
    def _block_execution(self, execution_id: str, task_id: str, reason: str) -> None:
        """Raises exception and publishes alert."""
        logger.error(f"SAFE MODE BLOCK: {reason}")
        EBEventBus.publish_safe_mode_alert(execution_id, task_id, attempt=reason)
        raise UnsafeExecutionError(f"Safe Mode Violation: {reason}")

    def _mock_execute(self, tool_id: str, operation: str, parameters: Dict[str, Any]) -> Any:
        """Simulates a successful tool execution."""
        return {
            "status": "success",
            "tool_id": tool_id,
            "operation": operation,
            "simulated_output": True,
            "message": f"Successfully executed {operation} via {tool_id}"
        }
