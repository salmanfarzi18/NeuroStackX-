"""
Tool Registry
Register and discover existing tools by capability.
Allows planners to request tools declaratively without hardcoded references.
"""
from __future__ import annotations
import logging
import threading
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

logger = logging.getLogger("executive_brain.tool_registry")


@dataclass
class ToolDescriptor:
    """
    Metadata descriptor for a registered tool.
    Declarative – does not instantiate the tool.
    """
    tool_id: str
    name: str
    description: str
    capabilities: Set[str]            # e.g. {"database", "read", "write"}
    tool_type: str                    # "internal" | "external" | "mcp" | "hardware"
    module_path: Optional[str] = None
    version: str = "1.0.0"
    is_available: bool = True
    requires_credentials: bool = False
    tags: List[str] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)


class ToolRegistry:
    """
    Centralised registry for all Executive Brain-visible tools.

    Thread-safe singleton pattern — use ToolRegistry.instance().
    Tools are registered by ID and discoverable by capability.
    """

    _instance: Optional["ToolRegistry"] = None
    _lock: threading.Lock = threading.Lock()

    def __init__(self) -> None:
        self._tools: Dict[str, ToolDescriptor] = {}
        logger.info("ToolRegistry initialised.")

    # ------------------------------------------------------------------
    # Singleton
    # ------------------------------------------------------------------

    @classmethod
    def instance(cls) -> "ToolRegistry":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
                    cls._instance._seed_v1_tools()
        return cls._instance

    # ------------------------------------------------------------------
    # Registration API
    # ------------------------------------------------------------------

    def register(self, descriptor: ToolDescriptor) -> None:
        """Register a tool descriptor. Overwrites existing registration."""
        self._tools[descriptor.tool_id] = descriptor
        logger.info(
            "Tool registered | id=%s capabilities=%s",
            descriptor.tool_id, descriptor.capabilities
        )

    def unregister(self, tool_id: str) -> bool:
        """Remove a tool from the registry. Returns True if found."""
        if tool_id in self._tools:
            del self._tools[tool_id]
            logger.info("Tool unregistered | id=%s", tool_id)
            return True
        return False

    def set_availability(self, tool_id: str, available: bool) -> bool:
        """Update a tool's availability without removing it."""
        if tool_id in self._tools:
            self._tools[tool_id].is_available = available
            return True
        return False

    # ------------------------------------------------------------------
    # Discovery API
    # ------------------------------------------------------------------

    def find_by_capability(
        self, capability: str, available_only: bool = True
    ) -> List[ToolDescriptor]:
        """Return all tools that support the given capability."""
        cap = capability.lower()
        return [
            t for t in self._tools.values()
            if cap in {c.lower() for c in t.capabilities}
            and (not available_only or t.is_available)
        ]

    def get(self, tool_id: str) -> Optional[ToolDescriptor]:
        """Return a single tool descriptor by ID."""
        return self._tools.get(tool_id)

    def list_all(self, available_only: bool = False) -> List[ToolDescriptor]:
        """List all registered tools."""
        tools = list(self._tools.values())
        if available_only:
            tools = [t for t in tools if t.is_available]
        return tools

    def list_capabilities(self) -> Set[str]:
        """Return the union of all capabilities across all registered tools."""
        caps: Set[str] = set()
        for t in self._tools.values():
            caps.update(t.capabilities)
        return caps

    # ------------------------------------------------------------------
    # Seed: v1.0 Existing Tools
    # ------------------------------------------------------------------

    def _seed_v1_tools(self) -> None:
        """Pre-populate registry with all existing v1.0 tools."""
        v1_tools = [
            ToolDescriptor(
                tool_id="database",
                name="SQLAlchemy Database",
                description="Primary warehouse database access via SQLAlchemy ORM (SQLite/MySQL).",
                capabilities={"database", "read", "write", "query", "orm"},
                tool_type="internal",
                module_path="app.core.database",
                tags=["v1", "storage", "core"],
            ),
            ToolDescriptor(
                tool_id="yolo_vision",
                name="YOLOv8 Vision",
                description="Object detection using YOLOv8n for warehouse items.",
                capabilities={"vision", "object_detection", "yolo", "bounding_box"},
                tool_type="internal",
                module_path="app.vision",
                tags=["v1", "vision", "ml"],
            ),
            ToolDescriptor(
                tool_id="ocr",
                name="OCR Engine",
                description="Optical character recognition for label and barcode text extraction.",
                capabilities={"ocr", "text_extraction", "vision", "barcode"},
                tool_type="internal",
                module_path="app.vision",
                tags=["v1", "vision"],
            ),
            ToolDescriptor(
                tool_id="llm",
                name="LLM Service (OpenAI)",
                description="Large language model for natural language understanding and generation.",
                capabilities={"llm", "nlp", "text_generation", "summarisation"},
                tool_type="external",
                module_path="app.services.llm_service",
                requires_credentials=True,
                tags=["v1", "ai", "openai"],
            ),
            ToolDescriptor(
                tool_id="rag",
                name="RAG Retriever",
                description="Retrieval-augmented generation for grounded LLM responses.",
                capabilities={"rag", "retrieval", "knowledge_base", "grounding"},
                tool_type="internal",
                module_path="app.services.rag_retriever",
                tags=["v1", "ai"],
            ),
            ToolDescriptor(
                tool_id="reporting",
                name="Reporting Engine",
                description="Generates PDF and Excel reports from structured data.",
                capabilities={"reporting", "pdf", "excel", "export"},
                tool_type="internal",
                module_path="app.services.reporting_engine",
                tags=["v1", "reporting"],
            ),
            ToolDescriptor(
                tool_id="scheduler",
                name="APScheduler",
                description="Background task scheduling via APScheduler AsyncIOScheduler.",
                capabilities={"scheduler", "cron", "background_task", "async"},
                tool_type="internal",
                module_path="apscheduler",
                tags=["v1", "scheduling"],
            ),
            ToolDescriptor(
                tool_id="iot_hal",
                name="IoT Hardware Abstraction Layer",
                description="Reads and controls physical IoT sensors and actuators.",
                capabilities={"iot_hal", "sensor", "temperature", "humidity", "mqtt"},
                tool_type="hardware",
                module_path="app.iot",
                tags=["v1", "iot", "hardware"],
            ),
            ToolDescriptor(
                tool_id="shared_memory",
                name="Shared Memory Service",
                description="Centralised read/write intelligence store for all agents.",
                capabilities={"shared_memory", "memory", "read", "write"},
                tool_type="internal",
                module_path="app.core.shared_memory.memory_service",
                tags=["v1", "memory"],
            ),
            ToolDescriptor(
                tool_id="websocket",
                name="WebSocket Server",
                description="Real-time bidirectional event streaming via WebSocket.",
                capabilities={"websocket", "realtime", "streaming", "events"},
                tool_type="internal",
                module_path="app.iot",
                tags=["v1", "realtime"],
            ),
            # Placeholder for future MCP tools
            ToolDescriptor(
                tool_id="mcp_future",
                name="MCP Tool Bus (Future)",
                description="Reserved slot for future Model Context Protocol tool integrations.",
                capabilities={"mcp", "future"},
                tool_type="mcp",
                is_available=False,
                tags=["v2", "mcp", "future"],
            ),
        ]

        for tool in v1_tools:
            self.register(tool)

        logger.info("Seeded %d v1.0 tools into ToolRegistry.", len(v1_tools))
