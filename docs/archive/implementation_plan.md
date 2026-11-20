# Month 5: Executive Decision Agent Implementation Plan

The Executive Decision Agent acts as the central brain of the Multi-Agent Intelligence Layer, taking outputs from all preceding agents (Demand, Inventory, Cost, Risk, Slow Moving) to make final, optimized business decisions with calculated confidence, priority, and structured reasoning.

## User Review Required

> [!IMPORTANT]
> Please review the scoring weights and ensure they align with the business goals:
> Demand = 35%, Inventory = 25%, Cost = 20%, Risk = 15%, Promotion = 5%.

> [!WARNING]
> Database Migration: We will add four new tables (`ExecutiveDecisions`, `ExecutiveConflicts`, `ExecutiveSimulations`, `ExecutiveKnowledgeBase`) to the SQLite `warehouse.db`. I will handle the SQLAlchemy schema and migration script.

## Open Questions

1. For the `ExecutiveKnowledgeBase`, tracking "outcome" and "success_score" implies a feedback loop. Since this is an initial implementation, should we mock these outcomes or base them on simulated data? 
2. Are there specific conflict resolution rules you want prioritized? For example, does Risk always override Cost if stockout is critical? I will implement basic logic but can adjust based on your preference.

## Proposed Changes

### Database Layer
#### [MODIFY] `backend/app/models/models.py`
Add the following new tables:
- `ExecutiveConflicts`
- `ExecutiveDecisions`
- `ExecutiveSimulations`
- `ExecutiveKnowledgeBase`

#### [MODIFY] `backend/migrate.py`
Update the migration script to safely create the new tables in the existing SQLite database.

---

### Backend Logic - Executive Agent
#### [NEW] `backend/app/agents/executive_agent/models.py` & `schemas.py` & `utils.py`
Define Pydantic models, internal data structures, and helper functions for the executive layer.

#### [NEW] `backend/app/agents/executive_agent/scoring_engine.py`
Implements the weighted formula: 
`Executive Score = (Demand × 0.35) + (Inventory × 0.25) + (Cost × 0.20) + (Risk × 0.15) + (Promotion × 0.05)`

#### [NEW] `backend/app/agents/executive_agent/conflict_resolver.py`
Detects cross-agent disagreements (e.g., Inventory wants to order 200, Cost says budget is 100) and resolves them, logging the conflict to the DB.

#### [NEW] `backend/app/agents/executive_agent/priority_engine.py`
Classifies decision priority (Critical, High, Medium, Low) based on the combined risk and demand parameters.

#### [NEW] `backend/app/agents/executive_agent/explainability_engine.py`
Generates structured natural language reasoning combining the outputs of all agents.

#### [NEW] `backend/app/agents/executive_agent/simulation_engine.py`
Simulates alternative decision scenarios (e.g., ordering 50 vs 100 vs 150 units) evaluating expected revenue, cost, and inventory health.

#### [NEW] `backend/app/agents/executive_agent/knowledge_base.py`
Manages the historical tracking of decisions, success rates, and business impacts.

#### [NEW] `backend/app/agents/executive_agent/decision_engine.py`
Coordinates the scoring, conflict, priority, explainability, and simulation engines to arrive at the final decision.

#### [NEW] `backend/app/agents/executive_agent/service.py`
Main service layer to interface with the database and run the agent for all products.

---

### Orchestration & API Layer
#### [MODIFY] `backend/app/agents/orchestrator/service.py`
Integrate the `ExecutiveAgentService` as Phase 5. The pipeline will become:
`Demand → Inventory → Cost → Risk → Slow Moving → Executive`

#### [NEW] `backend/app/routers/executive_agent.py`
Expose the requested endpoints:
- `POST /run`
- `GET /decisions`
- `GET /product/{id}`
- `GET /high-priority`
- `GET /conflicts`
- `GET /simulations`
- `GET /knowledge-base`

#### [MODIFY] `backend/app/main.py`
Register the `executive_agent` router.

---

### Frontend UI Upgrades
#### [MODIFY] `frontend/src/lib/api.ts`
Add API calls for the new Executive Agent endpoints.

#### [NEW] `frontend/src/app/(dashboard)/executive-ai/page.tsx`
Create the Executive Dashboard. Sections will include:
- Executive Decision Center
- Pending/Approved/Critical Decisions lists
- Decision Timeline
- Conflict Resolution History
- Business Impact Metrics

#### [MODIFY] `frontend/src/app/(dashboard)/ai-center/page.tsx`
Upgrade the AI Center to include Executive Agent Status, total decisions, average confidence, simulation runs, and conflict counts.

#### [MODIFY] `frontend/src/app/(dashboard)/recommendations/page.tsx`
Upgrade the Recommendations Center to include the Executive Decisions feed.

## Verification Plan

### Automated Tests
- Import verification of all new modules.

### Manual Verification
- Run the full pipeline via the UI `Run All Agents` button.
- Check the orchestrator completes `< 5 seconds`.
- Verify Executive Decisions, Conflicts, and Simulations populate correctly in the frontend.
- Ensure the AI Center updates properly.
