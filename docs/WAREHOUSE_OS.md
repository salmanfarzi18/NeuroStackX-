# NeuroStackX OS

## Gap and regression audit

| Area | Existing workspace | New implementation and boundary |
| --- | --- | --- |
| Inventory and identity | FastAPI, session cookies, operator roles, a 36-SKU Chennai demo database, SQLite for development and MySQL for production | The simulator reads catalogue items, lots, sales, and forecasts. Simulated mutations go into a dedicated database. |
| Fulfillment | Sales by product, procurement drafts, planning, and independent sensor and vision tools | A shared order queue and receipt journal track receiving checks, earliest-expiry picking, packing, test labels, and SLA outcomes. |
| Floor map | Independent 3D and IoT views | The Command Center connects a 3D scene and interactive floor plan to current vehicle positions, routes, and zones. The preceding console is at /operations-console. |
| Intelligence | A local YOLO detector and stored sales history | Photo inference, EasyOCR with cached weights, chronological LSTM and XGBoost evaluation, Isolation Forest scoring, and multi-vehicle A* routing. Vision labels depend on the installed weights. |
| Persistence | Synchronous SQLAlchemy for the existing WMS | Async SQLAlchemy supports a SQLite file or an explicit PostgreSQL URL for the simulator. The WMS retains its existing database configuration. |
| Site deployment | Portfolio architecture and simulated operations | Physical vehicle and freezer control, RFID gateways, automatic carrier labels, marketplace orders, and measured business results require field integrations and acceptance tests. |

## Run on Windows

From the repository root, install the backend and frontend dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm.cmd --prefix frontend ci
```

Run these commands from the repository root in the first PowerShell terminal. The seed flag initializes an empty local development database with the Chennai catalogue.

```powershell
$python = (Resolve-Path .\.venv\Scripts\python.exe).Path
Set-Location backend
$env:DATABASE_MODE = 'sqlite'
$env:WAREHOUSE_OS_SEED_CATALOG = 'true'
$env:WAREHOUSE_OS_OCR_PATH = Join-Path $PWD '.warehouse-models'
$env:WAREHOUSE_OS_OCR_DOWNLOAD = 'true'
$env:CORS_ORIGINS = '["http://localhost:3011","http://127.0.0.1:3011"]'
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8003 --ws-max-size 16384
```

Run these commands from the repository root in a second terminal.

```powershell
Set-Location frontend
$env:NEUROSTACK_BACKEND_URL = 'http://127.0.0.1:8003/api'
$env:NEUROSTACK_SITE_URL = 'http://127.0.0.1:3011'
$env:NEXT_PUBLIC_WAREHOUSE_DEMO = 'true'
npm.cmd run build -- --webpack
npm.cmd run start -- --hostname 127.0.0.1 --port 3011
```

Open [Command Center](http://127.0.0.1:3011/command-center). A newly seeded development installation accepts the demo login listed in [README](../README.md). The local prototype in this workspace uses backend/warehouse-india-demo.db as its catalogue. EasyOCR downloads its weights on first use when enabled. Disable downloads after caching the weights for offline use. Set WAREHOUSE_OS_YOLO_PATH to a trusted weights file to run an alternate detector, such as a warehouse-trained YOLO11 model.

## Docker Compose

```sh
docker compose up --build
```

Compose binds both servers to the loopback interface and stores SQLite files, reports, captures and OCR weights in the demo-warehouse volume. The published ports match the Windows instructions. A managed PostgreSQL connection in `DATABASE_URL` can serve both warehouse records and simulator state. Use `WAREHOUSE_OS_DATABASE_URL` only when the simulator needs a distinct database.

## Demonstrate the flow

1. Sign in and open Command Center. Confirm Live telemetry and inspect an AGV or storage rack.
2. Start an order cycle. In Workflow, follow the receipt through the pick, dispatch label, and ETA update.
3. Inject Flash surge, Cold chain spike, or AGV fault. Confirm the queue, cold-chain alerts, and fleet state respond.
4. Open Agent Fleet and change a permitted threshold. Open Intelligence to calculate a forecast on recorded sales history and analyze a receiving photo.
5. Open Benchmark after a dispatch and change the manual baseline. The calculator uses measured simulated cycle time and the entered assumptions.

The authenticated WebSocket sends state every 1.5 seconds and responds to a JSON ping with a pong. It checks the browser origin and periodically revalidates the session. The browser uses HTTP refresh when an upgrade is unavailable. HTTP mutations use the existing workspace permissions. Procurement and promotions produce simulated drafts, and dispatch produces a test label.

The root URL opens Command Center for signed-in visitors and shows the product site to public visitors.
