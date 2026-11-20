# Policy Engine Design

**Module:** `app.executive_brain.policy_engine`

---

## Purpose

The Policy Engine defines and evaluates rules that govern how the Executive Brain may act. Policies cover approvals, retries, escalation, and execution limits. Sprint 1 implements evaluation logic only — no connection to business logic or autonomous enforcement.

---

## PolicyDefinition Schema

```python
class PolicyDefinition(BaseModel):
    policy_id: str               # UUID v4
    name: str                    # Unique name (e.g. "max_retries")
    action: PolicyAction         # APPROVAL | RETRY | ESCALATION | ...
    description: str
    parameters: Dict[str, Any]   # Policy-specific key-value config
    is_active: bool
    priority: int                # Lower = evaluated first
    created_at: datetime
```

---

## Built-in Policies (6)

| Policy Name | Action | Parameters | Priority |
|---|---|---|---|
| `max_retries` | RETRY | `max: 3` | 10 |
| `escalation_confidence_threshold` | ESCALATION | `threshold: 0.40` | 20 |
| `auto_approve_low_risk` | APPROVAL | `min_confidence: 0.85`, `allowed_risk_levels: ["Low"]` | 30 |
| `execution_timeout` | TIMEOUT | `timeout_seconds: 300` | 40 |
| `max_parallel_tasks` | EXECUTION_LIMIT | `max: 5` | 50 |
| `rate_limit_llm_calls` | RATE_LIMIT | `max_calls_per_minute: 30` | 60 |

---

## Evaluation Logic

`PolicyEngine.evaluate(action_requested, context)` → `PolicyDecision`

### Retry Actions (`"retry"` in action string)

| Condition | Outcome |
|---|---|
| `retry_count < max_retries` | `RETRY_ALLOWED` + `allow_execution=True` |
| `retry_count >= max_retries` | `RETRY_EXHAUSTED` + `allow_execution=False` |

### Approval Actions (`"approve"` or `"execute"` in action string)

| Condition | Outcome |
|---|---|
| `confidence >= 0.85` AND `risk_level in ["Low"]` | `APPROVED` |
| `confidence < 0.40` | `ESCALATE` (overrides below) |
| Otherwise | `PENDING_HUMAN` |

### Rate Limit Actions (`"llm"` or `"rate"` in action string)

| Condition | Outcome |
|---|---|
| `calls_this_minute < 30` | `APPROVED` |
| `calls_this_minute >= 30` | `DENIED` |

---

## PolicyDecision Schema

```python
class PolicyDecision(BaseModel):
    decision_id: str
    action_requested: str
    policies_evaluated: List[str]    # Policy names consulted
    outcome: PolicyDecisionOutcome
    reason: str                      # Human-readable explanation
    allow_execution: bool            # True = proceed; False = blocked
    metadata: Optional[Dict]
    evaluated_at: datetime
```

---

## Outcome Values

| Outcome | Meaning |
|---|---|
| `APPROVED` | Action may proceed |
| `DENIED` | Action blocked by policy |
| `ESCALATE` | Route to human or higher authority |
| `PENDING_HUMAN` | Awaiting human review |
| `RETRY_ALLOWED` | Retry permitted |
| `RETRY_EXHAUSTED` | Retry limit reached |

---

## API

```python
engine = PolicyEngine.instance()

# Evaluate
decision = engine.evaluate("retry_task", {"retry_count": 2})

# Manage policies
engine.register_policy(policy_definition)
policy = engine.get_policy("max_retries")
policies = engine.list_policies(action_filter=None, active_only=True)
engine.deactivate("max_retries")
```
