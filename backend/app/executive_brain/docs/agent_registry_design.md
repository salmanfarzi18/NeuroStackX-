# Agent Registry Design

**Module:** `app.executive_brain.agent_registry`

---

## Purpose

The Agent Registry provides a centralised catalogue of all AI agents in the NeuroStackX ecosystem. It supports registration by metadata and discovery by capability without requiring any changes to existing agent implementations.

---

## Design

### Singleton Pattern
`AgentRegistry.instance()` returns the shared singleton. Thread-safe via `threading.Lock`. Auto-seeds all v1.0 agents on first instantiation.

### AgentDescriptor

```python
@dataclass
class AgentDescriptor:
    agent_id: str               # Unique string ID
    name: str                   # Human-readable name
    description: str            # What the agent does
    capabilities: Set[str]      # e.g. {"inventory", "reorder"}
    module_path: str            # Python import path (documentation only)
    version: str                # Default "1.0.0"
    is_active: bool             # Soft deactivation flag
    tags: List[str]             # Free-form labels
    metadata: Dict              # Arbitrary extra data
```

---

## Pre-seeded v1.0 Agents (15 agents)

| Agent ID | Name | Key Capabilities |
|---|---|---|
| `inventory_agent` | Inventory Agent | inventory, reorder, safety_stock |
| `demand_agent` | Demand Agent | demand, forecast, prediction |
| `cost_agent` | Cost Agent | cost, pricing, budget |
| `risk_agent` | Risk Agent | risk, expiry_risk, shortage_risk |
| `slow_moving_agent` | Slow Moving Agent | slow_moving, clearance |
| `fast_moving_agent` | Fast Moving Agent | fast_moving, replenishment |
| `expiry_agent` | Expiry Agent | expiry, perishables |
| `promotion_agent` | Promotion Agent | promotion, marketing |
| `procurement_agent` | Procurement Agent | procurement, supplier |
| `executive_agent` | Executive Agent | orchestration, decision |
| `orchestrator_agent` | Orchestrator Agent | orchestration, scheduling |
| `digital_twin_agent` | Digital Twin Agent | digital_twin, simulation |
| `predictive_intelligence` | Predictive Intelligence | prediction, ml, forecast |
| `business_intelligence` | Business Intelligence | business_intelligence, kpi |
| `vision_agent` | Vision Agent | vision, object_detection, ocr |

---

## API

```python
registry = AgentRegistry.instance()

# Registration
registry.register(descriptor: AgentDescriptor) → None
registry.unregister(agent_id: str) → bool
registry.deactivate(agent_id: str) → bool

# Discovery
registry.discover(capability: str, active_only: bool = True) → List[AgentDescriptor]
registry.get(agent_id: str) → Optional[AgentDescriptor]
registry.list_all(active_only: bool = False) → List[AgentDescriptor]
registry.list_capabilities() → Set[str]
```

---

## Design Decisions

- **Declarative registration**: The registry holds descriptors, not agent instances. This prevents circular imports and allows lazy instantiation.
- **Non-invasive**: No existing agent code is modified.
- **Capability-based routing**: Sprint 2 Execution Engine queries `discover(capability)` to select the right agent for each task.
