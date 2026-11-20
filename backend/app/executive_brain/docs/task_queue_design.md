# Task Queue Design

The Task Queue (`task_queue/service.py`) provides persistence and state management for execution plan tasks.

## Storage Backends

1. **SQLAlchemy (Primary):** The queue is backed by the `eb_tasks` table in the main database. This ensures persistence across system restarts and supports multi-node deployment.
2. **In-Memory (Fallback):** If a database session is unavailable or an error occurs during commit, the service gracefully falls back to an in-memory dictionary store.

## Features

- **Enqueue:** Adds a task to the queue with initial status `queued` and retry count `0`.
- **Retrieve:** Fetch tasks by `task_id`, `plan_id`, or `goal_id`. Retrieval preserves the order defined by `order_index`.
- **Status Updates:** Supports updating task state (`queued`, `blocked`, `running`, `done`, `failed`, `skipped`) along with dynamic reassignment of agents or tools.
- **Retry Management:** Tracks retry counts for robust execution handling (to be utilized in Sprint 3).

## Data Model

The `EBTask` SQLAlchemy model includes:
- IDs (task, plan, goal)
- Text fields (title, description)
- Execution metadata (mode, dependencies, condition)
- Assignments (agent, tool)
- State tracking (status, retry_count)
