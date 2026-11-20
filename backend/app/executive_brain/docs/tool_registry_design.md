# Tool Registry Design

**Module:** `app.executive_brain.tool_registry`

---

## Purpose

The Tool Registry catalogues all tools (database connectors, ML models, APIs, hardware interfaces) available to the Executive Brain. Planners request tools by capability rather than hardcoded references, enabling loose coupling and future extensibility.

---

## Design

### ToolDescriptor

```python
@dataclass
class ToolDescriptor:
    tool_id: str                    # Unique identifier
    name: str                       # Human-readable name
    description: str                # What the tool does
    capabilities: Set[str]          # e.g. {"database", "read", "write"}
    tool_type: str                  # "internal" | "external" | "mcp" | "hardware"
    module_path: Optional[str]      # Python import path (documentation)
    version: str
    is_available: bool              # Soft availability flag
    requires_credentials: bool      # True if API key/secrets needed
    tags: List[str]
    metadata: Dict
```

---

## Pre-seeded v1.0 Tools (11 tools)

| Tool ID | Type | Key Capabilities |
|---|---|---|
| `database` | internal | database, read, write, query, orm |
| `yolo_vision` | internal | vision, object_detection, yolo |
| `ocr` | internal | ocr, text_extraction, barcode |
| `llm` | external | llm, nlp, text_generation |
| `rag` | internal | rag, retrieval, grounding |
| `reporting` | internal | reporting, pdf, excel |
| `scheduler` | internal | scheduler, cron, background_task |
| `iot_hal` | hardware | iot_hal, sensor, temperature |
| `shared_memory` | internal | shared_memory, memory, read, write |
| `websocket` | internal | websocket, realtime, streaming |
| `mcp_future` | mcp | mcp (unavailable, reserved) |

---

## API

```python
registry = ToolRegistry.instance()

# Registration
registry.register(descriptor: ToolDescriptor) → None
registry.unregister(tool_id: str) → bool
registry.set_availability(tool_id: str, available: bool) → bool

# Discovery
registry.find_by_capability(capability: str, available_only: bool = True) → List[ToolDescriptor]
registry.get(tool_id: str) → Optional[ToolDescriptor]
registry.list_all(available_only: bool = False) → List[ToolDescriptor]
registry.list_capabilities() → Set[str]
```

---

## MCP Tool Integration (Future)

The `mcp_future` slot reserves a position for future Model Context Protocol tool integrations. When MCP tools are available, they will be registered with `tool_type="mcp"` and queried by capability the same way as internal tools.

---

## Tool Type Classification

| tool_type | Description |
|---|---|
| `internal` | Python module within the NeuroStackX codebase |
| `external` | Third-party API (OpenAI, etc.) requiring credentials |
| `hardware` | Physical device interface (IoT HAL) |
| `mcp` | Future Model Context Protocol tool |
