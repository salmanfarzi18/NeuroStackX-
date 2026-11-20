# Planner API Design

Sprint 2 introduces 5 new endpoints in `executive_brain/planning_router.py`, mounted under `/api/v1/executive-brain`.

## Endpoints

### 1. `POST /plan`
- **Purpose:** Submits a raw text goal and returns a fully generated, validated execution plan.
- **Payload:** `{"goal_text": "Reduce expiry", "requested_by": "system", "tags": []}`
- **Pipeline:**
  1. Classifies the goal (domain, priority, urgency, etc.).
  2. Generates task templates and wires dependencies.
  3. Selects optimal agents and tools via scoring.
  4. Builds and validates the dependency DAG.
  5. Validates policies and capability requirements.
  6. Enqueues tasks and returns the plan with frontend visualisation data (JSON graph, timeline).

### 2. `GET /plan/{plan_id}`
- **Purpose:** Retrieves a previously generated plan from the store.

### 3. `GET /tasks/{goal_id}`
- **Purpose:** Retrieves the current task queue associated with a specific goal.

### 4. `GET /task-graph/{goal_id}`
- **Purpose:** Retrieves the DAG representation (nodes and edges) for a goal's tasks, used primarily by the frontend visualiser.

### 5. `GET /planner/status`
- **Purpose:** Health and diagnostic endpoint for all Sprint 2 planning subsystems (classifier, engines, registries, queues).
