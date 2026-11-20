# NEUROSTACKX — PHASE 6 LIVE SYSTEM WALKTHROUGH
## Multi-Agent + Executive Brain → 3D Digital Twin Decision Intelligence

This guide walks warehouse supervisors, engineers, and executive operators through the new Phase 6 capabilities integrated into the **NeuroStackX 3D Digital Twin Dashboard**.

---

### Step 1: Launch the System

1. **Backend Server**: Ensure the FastAPI server is running on port 8000:
   ```powershell
   cd backend
   .venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
   ```
2. **Frontend Dev Server**: Ensure Next.js is running on port 3000:
   ```powershell
   cd frontend
   npm run dev
   ```
3. **Open in Browser**: Navigate to `http://localhost:3000/warehouse-twin`.

---

### Step 2: Explore the 3D Digital Twin & Decision Diamonds

1. In the 3D viewport, observe the **floating octahedron diamonds** hovering at elevated positions above physical racks (A1–D4).
2. Note the canvas status badges in the top-left:
   - `3D SPATIAL ENGINE ACTIVE`
   - `16 RACKS (A1–D4)`
   - `IOT NODES`
   - `AI NODES`
   - `... DECISIONS`
3. Hover your mouse over any floating decision diamond:
   - The diamond expands with a soft-glass glow.
   - The cursor turns into a pointer.
4. Click a decision diamond:
   - The camera smoothly pans and zooms directly to the targeted rack and decision diamond.
   - The **DecisionInspector** automatically opens in the right sidebar.

---

### Step 3: Inspect Multi-Agent Consensus in DecisionInspector

1. Click the **Brain** tab in the top-right inspector tabs.
2. Select any decision (e.g. `#decision-16833` or `#decision-9742`).
3. Examine the structured sections:
   - **Header**: Action summary, Risk Badge (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`), and Autonomy State (`PENDING APPROVAL`, `AUTO APPROVED`).
   - **Explainable Reasoning**: Plain-language synthesis of why the Executive Brain selected this action.
   - **Contributing Multi-Agent Consensus**: Card list showing individual findings from the **Inventory Agent**, **Risk Agent**, **Forecast Agent**, **Expiry Agent**, and **Computer Vision Agent**.
   - **Conflict Resolution**: Explanation of any competing agent goals and how the Executive Brain resolved them.
   - **Operator Governance Actions**: Click **Approve Decision** to authorize the action. Notice the status badge dynamically updates to `APPROVED`.

---

### Step 4: Verify Correlated Decisions in RackInspector

1. In the 2D Matrix or on the 3D canvas, click **Rack A1** or **Rack A2**.
2. Notice the **Executive Decisions (Brain Consensus)** section highlighted in soft purple inside the `RackInspector`.
3. Clicking on any correlated decision card immediately shifts context directly into the `DecisionInspector`.

---

### Step 5: Filter and Action the Executive Decision Intelligence Ledger

1. Scroll down beneath the 3D canvas to the **Executive Decision Intelligence Ledger**.
2. Click through the category filter pills:
   - `ALL` — All autonomous multi-agent recommendations.
   - `PROCURE` — Stock replenishment and purchase orders.
   - `EXPIRY` — Imminent batch expiry clearance actions.
   - `MONITOR` — Routine telemetry and safety checks.
   - `REBALANCE` — Inter-rack inventory reallocations.
   - `ANOMALY` — Discrepancies flagged by Computer Vision audits.
3. Click the **Focus in 3D & Inspect** button on any decision card:
   - The viewport automatically scrolls to the 3D canvas.
   - The camera focuses on the exact spatial target.
   - The `DecisionInspector` opens with live data.

---

### Phase 6 Verification Summary

All Phase 6 features operate strictly on real database-backed state, adhere to the risk-based autonomy governance policy, and preserve 100% of all Phase 1–5 geometry, IoT telemetry, and computer vision models.
