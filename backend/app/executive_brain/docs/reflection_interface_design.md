# Reflection Interface Design

**Module:** `app.executive_brain.reflection`

---

## Purpose

The Reflection Interface is the standard mechanism for recording what happened when a task was executed. All agents that execute tasks write a `ReflectionRecord` to this interface.

Sprint 1 scope: **Record, retrieve, and summarise only.** No learning, no self-improvement.

---

## ReflectionRecord Schema

```python
class ReflectionRecord(BaseModel):
    reflection_id: str               # UUID v4
    context_id: str                  # Parent execution context
    task_id: str                     # Task being reflected upon
    agent_id: Optional[str]          # Agent that ran the task
    outcome: ReflectionOutcome       # SUCCESS | FAILURE | PARTIAL | SKIPPED
    confidence: float                # 0.0–1.0
    error_message: Optional[str]     # Human-readable error (failure)
    error_code: Optional[str]        # Machine error code
    retry_suggestion: RetryStrategy  # IMMEDIATE | BACKOFF | MANUAL | ESCALATE | ABANDON
    retry_count: int                 # Attempts so far
    max_retries: int                 # Policy-defined limit
    observations: List[str]         # Free-form notes
    metrics: Optional[Dict]          # e.g. {"duration_ms": 450}
    recorded_at: datetime
```

---

## Outcome Types

| Outcome | Meaning |
|---|---|
| `SUCCESS` | Task completed as expected |
| `FAILURE` | Task failed; no useful output |
| `PARTIAL` | Task partly succeeded |
| `SKIPPED` | Task deliberately not run (dependency failed) |

---

## Retry Strategies

| Strategy | When to Use |
|---|---|
| `IMMEDIATE` | Transient failure; retry instantly |
| `BACKOFF` | Resource contention; wait before retrying |
| `MANUAL` | Default; requires human or orchestrator decision |
| `ESCALATE` | Confidence too low; escalate to higher authority |
| `ABANDON` | Retry limit reached; do not retry |

---

## API

```python
ri = ReflectionInterface.instance()

# Record
record = ri.record(context_id, task_id, outcome, confidence, **kwargs)
record = ri.record_from_task(task, context_id, outcome, confidence)

# Retrieve
records = ri.get_records(context_id, outcome_filter=None)
record = ri.get_record(reflection_id)

# Summarise
summary = ri.summarise(context_id)  # → ReflectionSummary

# Clear
ri.clear(context_id)
```

---

## ReflectionSummary

```python
class ReflectionSummary(BaseModel):
    context_id: str
    total_tasks: int
    succeeded: int
    failed: int
    partial: int
    skipped: int
    average_confidence: float
    overall_outcome: ReflectionOutcome
    records: List[ReflectionRecord]
    generated_at: datetime
```

**Overall outcome logic:**
- Any FAILURE → `FAILURE`
- Any PARTIAL (no FAILURE) → `PARTIAL`
- All SUCCESS → `SUCCESS`
- Otherwise → `PARTIAL`

---

## Sprint 2 Extension Points

- Persist `ReflectionRecord` to a DB table.
- Connect to learning engine to identify improvement patterns.
- Feed low-confidence reflections into the Policy Engine for automatic escalation.
