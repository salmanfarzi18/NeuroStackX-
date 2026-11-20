"""
Executive Brain – v2.0 Sprint 1
Modular orchestration subsystem that sits above all v1.0 agents.

Public surface:
  - GoalEngine
  - Planner
  - TaskDecomposer
  - AgentRegistry
  - ToolRegistry
  - ContextFactory / ContextStore
  - MemoryManager
  - ReflectionInterface
  - ConfidenceEngine
  - PolicyEngine
  - router  (FastAPI APIRouter)
"""
from .goal_engine import GoalEngine, GoalValidationError, GoalClassifier
from .planner import Planner
from .task_decomposer import TaskDecomposer
from .agent_registry import AgentRegistry, AgentDescriptor
from .tool_registry import ToolRegistry, ToolDescriptor
from .execution_context import ContextFactory, ContextStore
from .memory_manager import MemoryManager
from .reflection import ReflectionInterface
from .confidence_engine import ConfidenceEngine, ConfidenceScore, RiskLevel
from .policy_engine import PolicyEngine
from .router import router

__version__ = "2.0.0-sprint1"

__all__ = [
    "GoalEngine", "GoalValidationError", "GoalClassifier",
    "Planner",
    "TaskDecomposer",
    "AgentRegistry", "AgentDescriptor",
    "ToolRegistry", "ToolDescriptor",
    "ContextFactory", "ContextStore",
    "MemoryManager",
    "ReflectionInterface",
    "ConfidenceEngine", "ConfidenceScore", "RiskLevel",
    "PolicyEngine",
    "router",
    "__version__",
]
