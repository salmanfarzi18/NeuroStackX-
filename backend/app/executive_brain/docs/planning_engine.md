# Planning Engine Design

The Planning Engine (`planner/planner2.py`) is the core of the Executive Brain Sprint 2. It takes a classified goal and converts it into a structured, multi-mode execution plan.

## Architecture

1. **Templates:** Contains `PLAN_TEMPLATES` for 8 business domains (Inventory, Finance, Vision, Supply Chain, Promotion, IoT, Security, Business Intelligence) + `multi_domain` + `unknown`.
2. **Task Generation:** Instantiates `PlanTask2` objects for each step defined in the template.
3. **Dependency Wiring:** Replaces human-readable dependency names with generated UUIDs.
4. **Execution Modes:** Supports sequential, parallel, conditional, and dependent execution modes.

## Execution Modes

- **Sequential (`sequential`):** Executes after the previous task (or specified dependencies) completes successfully.
- **Parallel (`parallel`):** Executes concurrently with other tasks in the same `parallel_group`. Group completion time is the maximum duration of its members.
- **Conditional (`conditional`):** Only executes if a specific condition (e.g. `risk_level:high`) is met during runtime.
- **Dependent (`dependent`):** Waits for multiple specific tasks to complete, often aggregating their results.

## Duration Estimation

The engine estimates the critical path duration by summing sequential task durations and the maximum duration of each parallel group. This provides the `estimated_total_seconds` for the plan.
