# NeuroStackX — Autonomous Multi-Agent AI-Powered Warehouse & Digital Twin Platform

[![Next.js](https://img.shields.io/badge/Next.js-16.4.6-black?logo=next.js)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19.2.4-blue?logo=react)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind-v4-38B2AC?logo=tailwind-css)](https://tailwindcss.com/)
[![Three.js](https://img.shields.io/badge/Three.js-Native_3D-black?logo=three.js)](https://threejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://python.org/)
[![License](https://img.shields.io/badge/License-Proprietary-red)](#)

NeuroStackX is an enterprise-grade autonomous warehouse management and decision intelligence system. It combines a 15-agent autonomous executive brain, an interactive 3D digital twin built with native Three.js, real-time IoT & RFID telemetry monitoring, YOLOv8 computer vision object detection, and a high-contrast Light/Dark SaaS interface.

---

## Current development branch

Start with [Project state](PROJECT_STATE.md) for the verified milestone and outstanding work, then use the [Deployment guide](docs/DEPLOYMENT_GUIDE.md) for the current environment and schema setup. The site root is the public NeuroStack website and operations remain in the authenticated workspace.

## Key Capabilities

1. **Executive Multi-Agent Brain & Decision Intelligence**
   - 15 autonomous agents (Inventory, Demand, Cost, Risk, Slow-Moving, Fast-Moving, Expiry, Promotion, Procurement, Orchestrator, Executive, Vision, IoT HAL, Digital Twin, Business Intelligence).
   - Autonomous governance modes (Manual, Semi-Autonomous, Full Auto) with automated proposal consensus, risk checks, and execution rollback mechanisms.

2. **3D Warehouse Digital Twin (Native Three.js)**
   - Interactive 16-rack spatial coordinate engine with isometric and top-down camera presets.
   - Dedicated interactive inspectors for Racks, IoT hardware nodes, RFID portals, AI vision findings, and executive decisions.
   - Zero-recreation canvas persistence across dynamic Light and Dark theme toggles.

3. **IoT Telemetry & Computer Vision Integration**
   - Live sensor streams (DHT22 temperature/humidity, RFID RC522 scanners, load cells, ESP32-CAM nodes).
   - Anomaly detection pipeline with automated hardware alert dispatching.
   - YOLOv8-powered product detection and automated barcode scanning.

4. **Modern UI/UX Design System**
   - Full Light, Dark, and OS-following System modes with instant zero-FOUC client restoration.
   - WCAG AA contrast compliance across all 35 Next.js App Router views.
   - Recharts business analytics with theme-adaptive axis lines, tooltip cards, and series palettes.

---

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── agents/               # 15 domain-specific autonomous AI agents
│   │   ├── barcode/              # Barcode & QR vision extraction
│   │   ├── core/                 # DB configuration, auth & security routines
│   │   ├── executive_brain/      # Planner, consensus, memory & tools
│   │   ├── iot/                  # IoT HAL, RFID listeners & telemetry
│   │   ├── models/               # SQLAlchemy ORM schemas
│   │   ├── routers/              # REST & WebSocket API endpoints
│   │   ├── main.py               # FastAPI application entry point
│   │   └── seed.py               # Database initialisation & demo seeding
│   ├── executive_brain_tests/    # PyUnit test suite (132 tests)
│   ├── requirements.txt          # Python dependencies
│   └── run.py                    # Local uvicorn server runner
├── frontend/
│   ├── src/
│   │   ├── app/                  # Next.js 16 App Router (35 routes)
│   │   ├── components/           # UI components & 3D Twin inspectors
│   │   │   ├── twin/             # Three.js 3D canvas, controls & inspectors
│   │   │   └── ui/               # Cards, badges, buttons, theme switcher
│   │   ├── lib/                  # API client & helper utilities
│   │   └── store/                # Zustand stores (Auth, Theme)
│   ├── package.json
│   └── tsconfig.json
├── docs/                         # Architecture & phase verification reports
├── models/vision/                # YOLOv8 custom weights (best.pt)
├── scripts/                      # Data migration & audit utilities
├── vision/                       # Computer vision training pipelines
├── .env.example                  # Environment configuration template
├── .gitignore                    # Production git ignore rules
└── README.md
```

---

## Getting Started

### Prerequisites
- **Python**: 3.10, 3.11, or 3.12
- **Node.js**: 22.x is the tested version for this branch
- **Package Manager**: `npm`, `pnpm`, or `yarn`

---

### 1. Backend Setup

```bash
# Navigate to the backend directory
cd backend

# Create and activate a Python virtual environment
python -m venv .venv

# On Windows:
.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate

# Install backend dependencies
pip install -r requirements.txt

# Initialise and seed the SQLite database with demo data
python -m app.seed

# Start the FastAPI backend server (runs on http://127.0.0.1:8000)
python run.py
```

The interactive OpenAPI documentation will be accessible at:
- **Swagger UI**: `http://127.0.0.1:8000/docs`
- **ReDoc**: `http://127.0.0.1:8000/redoc`

---

### 2. Frontend Setup

```bash
# Open a new terminal and navigate to the frontend directory
cd frontend

# Install Node dependencies
npm install

# Start the Next.js development server (runs on http://localhost:3000)
npm run dev
```

For production builds:
```bash
npm run build -- --webpack
npm run start
```

---

### 3. Demo Credentials

The seeded database includes three role-based accounts:

| Role | Username | Password | Access Level |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `AdminPass123` | Full system access, agent triggers, approvals |
| **Manager** | `manager` | `ManagerPass123` | Analytics, inventory management, reports |
| **Staff** | `staff` | `StaffPass123` | Read-only views, barcode scanner access |

---

## Testing & Quality Assurance

### Backend Unit Tests
Execute the comprehensive PyUnit suite covering the multi-agent executive brain, consensus mechanisms, and planning engines:
```bash
python -m unittest discover -s backend/executive_brain_tests
```

### Frontend Typecheck & Build
Verify TypeScript safety and production asset compilation:
```bash
npm --prefix frontend run build
```

---

## License

Proprietary & Confidential. Built for Autonomous Multi-Agent AI Warehouse Operations.
