# Phase 13 Architecture Report: Warehouse Digital Twin Engine

## Architecture Overview
The **Warehouse Digital Twin Engine** creates a real-time virtual representation of the physical warehouse environment. It serves as the bridge between raw inventory status, physical webcam counts, and the Executive AI. It computes space utilization, functional zone congestion, warehouse health, relocation suggestions, and simulates future operational workloads under what-if scenarios.

```mermaid
graph TD
    DB[(SQLite / MySQL)] -->|Raw Data| DTService[DigitalTwinService]
    DTService --> RackEng[RackEngine]
    DTService --> ZoneEng[ZoneEngine]
    DTService --> HealthEng[HealthEngine]
    DTService --> SpaceOpt[SpaceOptimizer]
    DTService --> RelocEng[RelocationEngine]
    DTService --> EffEng[EfficiencyEngine]
    DTService --> PredEng[PredictiveEngine]
    DTService --> SimEng[SimulationEngine]
    DTService --> EventEng[EventEngine]
    
    DTService -->|Unified State| DTRouter[Digital Twin Router]
    DTRouter -->|Dashboard Payload| Frontend[Next.js Dashboard]
    
    DTService -->|Operational Intelligence| ExecService[ExecutiveAgentService]
    ExecService -->|Grounded Context| RAG[RAGRetriever / Chatbot]
```

---

## 1. Database Schema
Five new database tables have been added to the database to support persistent virtual coordinates and historical telemetry tracking:

1. **`warehouse_racks` (`WarehouseRack`)**:
   - Stores 2D coordinates (A1-D4) for layout racks, their overall capacities, current utilization, status levels (`LOW_UTILIZATION`, `HEALTHY`, `WARNING`, `CRITICAL`, `OVERLOADED`), and rack health scores.
2. **`rack_products` (`RackProduct`)**:
   - A junction table mapping physical inventory batches and quantities directly to coordinate racks.
3. **`warehouse_zones` (`WarehouseZone`)**:
   - Represents functional sections of the warehouse (`FAST_MOVING`, `SLOW_MOVING`, `EXPIRY`, `PROMOTION`, `RECEIVING`, `DISPATCH`), monitoring capacity thresholds.
4. **`digital_twin_events` (`DigitalTwinEvent`)**:
   - The centralized alert system logging high-fidelity events like `RACK_OVERLOAD`, `ZONE_CONGESTION`, `INVENTORY_MISMATCH`, and `MISSING_PRODUCT`.
5. **`warehouse_health_statistics` (`WarehouseHealthStatistics`)**:
   - Telemetry log recording periodic warehouse-wide KPIs (Accuracy, Utilization, Efficiency, Savings, Cost Impact) for charting and trend forecasting.

---

## 2. Twin Intelligence Engines
The engine consists of 9 decoupled, specialized sub-components coordinated by `DigitalTwinService`:

- **Rack Engine (`rack_engine.py`)**: Computes rack-level space utilization percentages and maps them to status thresholds (e.g. `WARNING` at 81-95%, `CRITICAL` at 96-100%, and `OVERLOADED` above 100%).
- **Zone Engine (`zone_engine.py`)**: Maps functional zones, calculates total utilization, and evaluates zone congestion risks.
- **Health Engine (`health_engine.py`)**: Evaluates a composite health score (0-100) using weighted stats (Inventory Accuracy, Expiry Risk, Stock Availability, Demand Fulfillment).
- **Space Optimizer (`space_optimizer.py`)**: Generates spatial balancing proposals to prevent localized rack overloads.
- **Relocation Engine (`relocation_engine.py`)**: Recommends coordinate-based relocations (e.g., Fast Movers to Dispatch, Expiring Batches to Promotion Zone).
- **Efficiency Engine (`efficiency_engine.py`)**: Computes a unified efficiency score (0-100) based on picking paths and inventory audits.
- **Predictive Engine (`predictive_engine.py`)**: Forecasts rack and zone storage trends for 7, 15, and 30 days based on demand forecasts.
- **Simulation Engine (`simulation_engine.py`)**: Sandboxes what-if operational workloads (e.g. Demand Doubles, Rack Failure, mass expiries).
- **Event Engine (`event_engine.py`)**: Evaluates warehouse state and auto-logs alerts in the event log.

---

## 3. Executive AI & RAG Integration
- **Executive Decision Flow**: The `ExecutiveAgentService` imports and executes `DigitalTwinService` to ground executive decisions in twin coordinates, appending spatial health, picking efficiencies, and active relocations directly to decision reasoning text.
- **RAG Grounding**: The `RAGRetriever` parsing rules were upgraded to fetch from the 5 digital twin tables, enabling the LLM assistant to answer queries like *"show overloaded racks"* or *"what is the space utilization forecast"* with live warehouse data.

---

## 4. Frontend & Security Architecture
- **Next.js Dashboard (`/warehouse-twin`)**: Renders a glassmorphic cockpit containing high-impact KPI tiles, a 2D coordinate grid of the A1-D4 racks, interactive rack inspect tooltips, functional zone heatmaps, alert lists, optimization centers, and the what-if simulation sandbox.
- **Role-Based Access Control (RBAC)**: Enforced on the backend router and respected in the frontend UI. Only users with `admin` or `manager` roles can execute the manual twin updates (`POST /api/digital-twin/run`) or run what-if sandbox simulations (`POST /api/digital-twin/simulate`). Staff-level accounts are restricted to read-only views.

---
**STATUS:** APPROVED ✅
