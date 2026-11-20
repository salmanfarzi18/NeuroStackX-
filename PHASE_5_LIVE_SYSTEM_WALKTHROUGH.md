# NEUROSTACKX — PHASE 5 LIVE DEMONSTRATION & WALKTHROUGH GUIDE
## AI/ML + Computer Vision → Digital Twin Spatial Intelligence

**Target Audience:** System Evaluators, Faculty Reviewers, Technical Stakeholders  
**System URL:** `http://localhost:3000/warehouse-twin`  
**Phase:** **PHASE 5 — LIVE DEMONSTRATION**

---

### Step 1: Navigating to the Digital Twin Viewport
1. Open your browser and navigate to `http://localhost:3000/warehouse-twin`.
2. Observe the high-performance **3D Isometric Warehouse Digital Twin** centerpiece.
3. Verify that all 16 warehouse racks (**A1–D4**) and 6 functional zones (Receiving, Bulk Storage, Fast-Moving, Cold Chain, Hazardous, Dispatch) are rendered in Three.js WebGL space.

---

### Step 2: Observing the 3D AI & Computer Vision Spatial Beacons
1. In the 3D viewport, note the floating, pulsing spherical beacon markers hovering over physical racks (e.g. `Rack A1`, `Rack B2`, `Rack D4`).
2. Notice the orbiting dynamic halo rings and floating billboard label sprites displaying:
   - AI Finding Title (e.g. `DEMAND SURGE PREDICTION`, `SAFETY STOCK REORDER`)
   - Inference Model Engine (e.g. `XGBoost v3.0.0`, `YOLOv8 best.pt`, `Rule-Based Analyzer`)
   - Exact Model Confidence (e.g. `92.4%`, `87.0%`)
3. Click the `AI Layer: ON / OFF` button in the top right of the 3D canvas header to test instantaneous beacon layer toggling.

---

### Step 3: Inspecting an AI Insight from the 3D Canvas
1. Hover your cursor over any 3D AI beacon marker. Observe the cursor changing to pointer with dynamic highlighting.
2. Click directly on an AI beacon.
3. Notice the smooth camera lerp animation focusing in on the target rack.
4. On the right-hand side, observe the **AI Insights Inspector** tab activating with:
   - **Severity & Model Status Badges** (`CRITICAL` / `WARNING` / `HEALTHY`, `LIVE_MODEL` / `RULE_BASED`)
   - **Model Engine & Confidence Score**
   - **Spatial Location Anchor** (`Rack A1`, `Zone Receiving Bay`)
   - **Target Inventory SKU & Batch**
   - **Supporting Numerical Evidence** (Lead Time, Forecast Quantities, Expiry Dates)

---

### Step 4: Inspecting a Rack to View Correlated Intelligence
1. Click on the `[Rack]` tab in the inspector switcher, or click directly on any 3D physical rack (e.g., `Rack A1`).
2. Scroll down in the **Rack Inspector** to the dedicated **"AI & CV Intelligence"** section.
3. Observe all active machine learning and agent findings specifically affecting that rack.
4. Click any finding from within the Rack Inspector to immediately jump to the full AI Insight breakdown.

---

### Step 5: Utilizing the Category-Filtered AI Intelligence Grid
1. Scroll down below the IoT hardware bar to the **"AI & Computer Vision Intelligence Insights"** panel.
2. Click through the category filter pills:
   - `[ALL]` — All combined findings
   - `[INVENTORY]` — Safety stock reorder suggestions
   - `[DEMAND]` — XGBoost multi-horizon demand spikes
   - `[RISK]` — Stockout & overstock risk matrix items
   - `[VISION]` — YOLOv8 visual audit scans & detections
   - `[EXPIRY]` — FEFO batch expiration assessments
3. Click the **"Focus in 3D & Inspect"** button on any card to verify that the 3D camera smoothly flies to and highlights that coordinate in space.

---

### Step 6: Verifying Non-Regression of IoT Hardware & RFID Trajectories
1. Switch to the `[IoT]` inspector tab or click any physical IoT sensor node (e.g., `TEMP-ZONE-A`, `WEIGHT-RACK-A1`).
2. Switch to the `[RFID]` inspector tab and click **"Authorized Pass"** or **"Unauthorized Alert"**.
3. Verify the animated 3D particle trajectory replaying the spatial movement path across warehouse coordinates in real time.
