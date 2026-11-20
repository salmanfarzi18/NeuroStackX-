# Memory Manager Design

**Module:** `app.executive_brain.memory_manager`

---

## Purpose

The Memory Manager provides centralized read/write access to two tiers of memory:

- **Working Memory**: Ephemeral in-process store with optional TTL. Fast reads/writes for current execution context data.
- **Long-term Memory**: Persistent store backed by the existing `SharedMemoryService` (DB). Survives process restarts.

---

## Two-Tier Architecture

```
┌─────────────────────────────────────┐
│         Memory Manager              │
│                                     │
│  ┌────────────────────────────────┐ │
│  │  Working Memory (in-process)   │ │
│  │  Dict[str, WorkingMemoryEntry] │ │
│  │  TTL support + auto-eviction   │ │
│  └────────────────────────────────┘ │
│                                     │
│  ┌────────────────────────────────┐ │
│  │  Long-term Memory              │ │
│  │  Dict[str, LongTermMemoryEntry]│ │
│  │  + DB bridge (SharedMemory)    │ │
│  └────────────────────────────────┘ │
└─────────────────────────────────────┘
```

---

## Working Memory

| Feature | Detail |
|---|---|
| Storage | In-process Python dict |
| Persistence | None (lost on restart) |
| TTL | Optional per-key `ttl_seconds` |
| Eviction | Lazy (on read) + explicit `list_working_keys()` |
| Thread safety | `threading.RLock` |

```python
mm.write_working("plan_status", "planning", ttl_seconds=300)
value = mm.read_working("plan_status")  # None if expired
```

---

## Long-term Memory

| Feature | Detail |
|---|---|
| Storage | In-process dict + optional DB via SharedMemoryService |
| Persistence | DB-backed when `db_session` is provided |
| TTL | None (permanent until explicitly deleted) |
| Thread safety | `threading.RLock` |

```python
mm.write_long_term("forecast_result", {"q4": 1250}, tags={"forecast"})
value = mm.read_long_term("forecast_result")
```

---

## API

```python
mm = MemoryManager.instance()

# Working Memory
mm.write_working(key, value, ttl_seconds=None, tags=None)
mm.read_working(key) → Optional[Any]
mm.delete_working(key) → bool
mm.list_working_keys(tag_filter=None) → List[str]

# Long-term Memory
mm.write_long_term(key, value, tags=None, db_session=None, agent_name="executive_brain")
mm.read_long_term(key) → Optional[Any]
mm.delete_long_term(key) → bool
mm.list_long_term_keys(tag_filter=None) → List[str]

# Diagnostics
mm.stats() → Dict[str, int]
```

---

## Integration with SharedMemoryService

When a `db_session` is passed to `write_long_term()`, the manager calls:

```python
SharedMemoryService.write_decision(
    db=db_session,
    agent_name=agent_name,
    decision=key,
    reason=f"Executive Brain long-term memory write: {key}",
    context_dict={"value": str(value), "tags": list(tags)},
)
```

This keeps the existing DB-backed memory store compatible with the Executive Brain without any schema changes.
