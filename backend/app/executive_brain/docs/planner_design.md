# Planner Design

**Module:** `app.executive_brain.planner`

---

## Purpose

The Planner converts a `GoalClassified` object into an `ExecutionPlan` — a fully-ordered list of `PlanTask` objects with dependency links, effort estimates, and capability requirements.

The Planner is declarative: it produces a *description* of what should happen, not an execution. The Execution Engine (Sprint 2) will enact the plan.

---

## Design: Domain Template System

Each `GoalCategory` maps to a named plan template — a list of ordered task blueprints. Templates capture domain-specific knowledge about what steps are required and in what order.

### Template Structure

```python
{
    "title": str,                          # Short task name
    "description": str,                    # What the task achieves
    "effort": EffortLevel,                 # TRIVIAL|SMALL|MEDIUM|LARGE|EXTRA_LARGE
    "agent": Optional[str],               # Required agent capability
    "tool": Optional[str],                 # Required tool capability
}
```

### Built-in Templates

| Category | Steps | Total Est. (seconds) |
|---|---|---|
| `inventory` | 4 | ~93 |
| `vision` | 4 | ~93 |
| `prediction` | 4 | ~378 |
| `iot` | 3 | ~18 |
| `business_intelligence` | 3 | ~375 |
| `demand` | 3 | ~78 |
| `risk` | 3 | ~78 |
| `cost` | 3 | ~78 |
| `procurement` | 3 | ~138 |
| `multi_domain` | 3 | ~375 |
| `unknown` | 2 | ~18 |

---

## Task Construction

For each template step, the Planner creates a `PlanTask` with:

- **`plan_id`**: ID of the parent plan.
- **`order_index`**: Position (0-based) in the task list.
- **`priority`**: Mapped from `GoalPriority` → `TaskPriority`.
- **`estimated_effort_seconds`**: From the effort-to-seconds map:

| EffortLevel | Seconds |
|---|---|
| TRIVIAL | 3 |
| SMALL | 15 |
| MEDIUM | 60 |
| LARGE | 300 |
| EXTRA_LARGE | 900 |

- **`dependencies`**: Each task (except the first) gets a `TaskDependency(depends_on_task_id=prev_task.task_id)` — sequential `finish_to_start` chain.
- **`tags`**: Category name applied to all tasks.

---

## Dependency Model

Sprint 1 implements **sequential finish-to-start** chains within a plan. Future sprints may add:
- Parallel groups (fan-out / fan-in)
- Optional dependencies
- Cross-plan dependencies

```
Task 0 ──[finish_to_start]──▶ Task 1 ──[finish_to_start]──▶ Task 2 ──▶ ...
```

---

## API

```python
planner = Planner()
plan: ExecutionPlan = planner.create_plan(classified_goal)
```

Returns an `ExecutionPlan` with:
- `plan_id` (UUID)
- `goal_id` reference
- `status = PlanStatus.READY`
- `tasks[]` list
- `total_tasks` count
- `estimated_total_seconds`
