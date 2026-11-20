"""
Agent Runtime Interface - Sprint 3
Standardizes agent interaction for the Execution Engine.
"""
from typing import Any, Dict, List
import abc


class BaseAgentRuntime(abc.ABC):
    """
    Standard interface for all AI agents executed by the Executive Brain.
    """

    def initialize(self) -> None:
        """Called before execution begins."""
        pass

    @abc.abstractmethod
    def execute(self, task: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executes the task using the agent's core logic.
        Returns a structured dictionary of results.
        """
        pass

    def validate(self) -> bool:
        """Validates agent readiness."""
        return True

    def cancel(self) -> None:
        """Cancels any running operations."""
        pass

    def pause(self) -> None:
        """Pauses execution."""
        pass

    def resume(self) -> None:
        """Resumes execution."""
        pass

    def shutdown(self) -> None:
        """Cleans up resources."""
        pass

    def health(self) -> str:
        """Returns agent health status."""
        return "healthy"

    def capabilities(self) -> List[str]:
        """Returns the agent's capabilities."""
        return []

    def metadata(self) -> Dict[str, Any]:
        """Returns agent metadata."""
        return {}
