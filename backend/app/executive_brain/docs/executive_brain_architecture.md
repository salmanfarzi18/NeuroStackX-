# Executive Brain Architecture

**NeuroStackX v2.0 – Sprint 1**

---

## Overview

The **Executive Brain** is NeuroStackX's central orchestration subsystem. It is a modular layer that sits *above* all existing v1.0 agents (Inventory, Vision, Prediction, IoT, Business Intelligence) and provides the architectural foundation for autonomous, goal-driven warehouse intelligence.

Sprint 1 establishes the architecture, interfaces, and schemas. Autonomous execution, learning, and self-improvement are deferred to later sprints.

---

## Design Principles

| Principle | How Applied |
|---|---|
| **Modularity** | Each component is a standalone Python package independently importable and testable |
| **Dependency Injection** | Components receive collaborators as constructor args; no global state beyond explicit singletons |
| **Type Safety** | All inter-component data flows through Pydantic v2 schemas |
| **Non-Invasive** | Zero modifications to existing v1.0 agents, routers, or DB schema |
| **Singleton Registries** | AgentRegistry, ToolRegistry, ContextStore, MemoryManager, ReflectionInterface, PolicyEngine use thread-safe singletons |
| **Clear Interfaces** | Every public method has explicit type signatures and docstrings |

---

## Module Map

```
backend/app/executive_brain/
├── __init__.py                     ← Public API surface
├── router.py                       ← FastAPI APIRouter (20+ endpoints)
│
├── schemas/                        ← All Pydantic schemas (shared data contracts)
│   ├── goal_schemas.py             ← GoalInput, GoalClassified, GoalCategory, GoalPriority
│   ├── plan_schemas.py             ← ExecutionPlan, PlanTask, TaskDependency
│   ├── task_schemas.py             ← Re-exports from plan_schemas
│   ├── context_schemas.py          ← ExecutionContext, AgentAssignment, HistoryEntry
│   ├── reflection_schemas.py       ← ReflectionRecord, ReflectionSummary
│   └── policy_schemas.py           ← PolicyDefinition, PolicyDecision
│
├── goal_engine/                    ← Accept, validate, classify, prioritize goals
│   ├── engine.py                   ← GoalEngine (main class)
│   └── classifiers.py              ← GoalClassifier (keyword-based heuristics)
│
├── planner/                        ← Convert classified goals → execution plans
│   └── planner.py                  ← Planner (domain-template based)
│
├── task_decomposer/                ← Break large tasks into sub-tasks
│   └── decomposer.py              ← TaskDecomposer
│
├── agent_registry/                 ← Register & discover v1.0 agents by capability
│   └── registry.py                 ← AgentRegistry (singleton), AgentDescriptor
│
├── tool_registry/                  ← Register & discover tools by capability
│   └── registry.py                 ← ToolRegistry (singleton), ToolDescriptor
│
├── execution_context/              ← Shared execution state lifecycle
│   └── context.py                  ← ContextFactory, ContextStore (singleton)
│
├── memory_manager/                 ← Working + long-term memory
│   └── manager.py                  ← MemoryManager (singleton)
│
├── reflection/                     ← Record task outcomes
│   └── interface.py                ← ReflectionInterface (singleton)
│
├── confidence_engine/              ← Unified confidence scoring
│   └── engine.py                   ← ConfidenceEngine, ConfidenceScore, RiskLevel
│
└── policy_engine/                  ← Approval, retry, escalation policies
    └── engine.py                   ← PolicyEngine (singleton), BUILT_IN_POLICIES
```

---

## Data Flow (Sprint 1 – Architecture Only)

```
Operator / Calling System
        │
        ▼ GoalInput
   ┌────────────┐
   │ GoalEngine │  ──classify──▶  GoalClassified
   └────────────┘
        │
        ▼ GoalClassified
   ┌─────────┐
   │ Planner │  ──create_plan──▶  ExecutionPlan + [PlanTask, ...]
   └─────────┘
        │
        ▼ PlanTask (per task)
   ┌──────────────────┐
   │ TaskDecomposer   │  ──decompose──▶  [PlanTask, ...]
   └──────────────────┘
        │
        ▼ Goal + Plan
   ┌────────────────────┐
   │  ContextFactory    │  ──create──▶  ExecutionContext
   └────────────────────┘
        │
        ▼ (stored in ContextStore)
   
   [Sprint 2: Execution Engine dispatches tasks to AgentRegistry / ToolRegistry]
   
        │
        ▼ Post-execution (per task)
   ┌─────────────────────┐
   │ ReflectionInterface  │  ──record──▶  ReflectionRecord
   └─────────────────────┘
        │
        ▼
   ┌──────────────────┐
   │ ConfidenceEngine │  ──score──▶  ConfidenceScore
   └──────────────────┘
        │
        ▼
   ┌───────────────┐
   │ PolicyEngine  │  ──evaluate──▶  PolicyDecision
   └───────────────┘
```

---

## Component Responsibilities

| Component | Responsibility | Sprint 1 Scope |
|---|---|---|
| **GoalEngine** | Accept, validate, classify, prioritize goals | ✅ Full |
| **Planner** | Goal → ordered task plan with dependencies | ✅ Full |
| **TaskDecomposer** | Large tasks → granular sub-tasks | ✅ Full |
| **AgentRegistry** | Agent registration and capability discovery | ✅ Full (15 agents seeded) |
| **ToolRegistry** | Tool registration and capability discovery | ✅ Full (11 tools seeded) |
| **ExecutionContext** | Shared execution state lifecycle | ✅ Full |
| **MemoryManager** | Working + long-term memory | ✅ Full |
| **ReflectionInterface** | Task outcome recording and summarization | ✅ Record/retrieve only |
| **ConfidenceEngine** | Unified confidence scoring | ✅ Full |
| **PolicyEngine** | Policy evaluation (approvals, retries, etc.) | ✅ Evaluation only |

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/api/v1/executive-brain/health` | Health check |
| POST | `/api/v1/executive-brain/goals` | Submit a goal |
| POST | `/api/v1/executive-brain/goals/{id}/plan` | Create execution plan |
| GET | `/api/v1/executive-brain/agents` | List agents |
| GET | `/api/v1/executive-brain/agents/capabilities` | List agent capabilities |
| GET | `/api/v1/executive-brain/agents/{id}` | Get specific agent |
| GET | `/api/v1/executive-brain/tools` | List tools |
| GET | `/api/v1/executive-brain/tools/capabilities` | List tool capabilities |
| GET | `/api/v1/executive-brain/tools/{id}` | Get specific tool |
| GET | `/api/v1/executive-brain/contexts` | List execution contexts |
| GET | `/api/v1/executive-brain/contexts/{id}` | Get execution context |
| POST | `/api/v1/executive-brain/reflect` | Record reflection |
| GET | `/api/v1/executive-brain/reflect/{id}/summary` | Reflection summary |
| POST | `/api/v1/executive-brain/confidence` | Compute confidence score |
| POST | `/api/v1/executive-brain/policies/evaluate` | Evaluate policy |
| GET | `/api/v1/executive-brain/policies` | List policies |

---

## What This Sprint Does NOT Include

- Autonomous agent invocation
- Learning or self-improvement
- Persistent DB tables for ExecutionContext or ReflectionRecord (Sprint 2)
- Streaming execution feedback
- Multi-agent coordination protocols
