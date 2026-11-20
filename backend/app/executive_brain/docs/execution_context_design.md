# Execution Context Design

**Module:** `app.executive_brain.execution_context`

---

## Purpose

The `ExecutionContext` is the single shared state object for one goal's entire lifecycle — from goal submission through planning, execution (Sprint 2), reflection, and completion. All components that need to communicate state during an execution pass the context object rather than exchanging messages.

---

## Schema

```python
class ExecutionContext(BaseModel):
    context_id: str                          # UUID v4
    goal: GoalClassified                     # The driving goal
    plan: Optional[ExecutionPlan]            # Execution plan (attached by Planner)
    tasks: List[PlanTask]                    # Flat task list from plan
    agent_assignments: List[AgentAssignment] # Task → Agent mappings
    tool_usage: List[ToolUsageRecord]        # Tool invocations
    intermediate_results: List[IntermediateResult]  # Partial outputs
    overall_confidence: float                # 0.0–1.0 aggregate confidence
    status: ContextStatus                    # Lifecycle state
    history: List[HistoryEntry]              # Timestamped audit log
    metadata: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime
```

---

## Status Lifecycle

```
CREATED ──▶ PLANNING ──▶ EXECUTING ──▶ COMPLETED
                │                 └──▶ PAUSED
                │                 └──▶ AWAITING_APPROVAL
                └──▶ FAILED
                └──▶ CANCELLED
```

---

## Supporting Types

### AgentAssignment
Maps a task to the agent selected to execute it.

### ToolUsageRecord
Records which tools were invoked, when, and with what result.

### IntermediateResult
Partial computation outputs stored during execution. Keyed by `result_key` for retrieval.

### HistoryEntry
Immutable timestamped log entry. Event types used in Sprint 1:
- `context_created`
- `plan_attached`
- `status_changed`

---

## ContextFactory

```python
ctx = ContextFactory.create(goal, plan)
```

Sets initial status:
- `CREATED` when no plan attached.
- `PLANNING` when plan is provided.
Automatically adds history entries.

---

## ContextStore

In-process thread-safe singleton. Stores all active contexts.

```python
store = ContextStore.instance()
store.save(ctx)
ctx = store.get(context_id)
store.update_status(context_id, ContextStatus.EXECUTING)
store.list_all()
store.delete(context_id)
```

**Sprint 2 Note**: Sprint 2 will add DB persistence via a new `execution_contexts` table so contexts survive server restarts.
