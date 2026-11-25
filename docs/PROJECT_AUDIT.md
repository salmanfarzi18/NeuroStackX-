# NeuroStackX project audit

Baseline commit `d259523` on `main`. Work is isolated on `codex/neurostack-platform`. The checkout skips training datasets, duplicate weights, and training logs to reduce transfer size. Those paths remain in Git.

| Area | Baseline evidence | Priority |
|---|---|---|
| Public navigation | Root redirected in the browser to sign-in or dashboard. Project information and public lead handling were absent. | Public landing and topic pages |
| Workspace authentication | Browser stored an access token and profile in localStorage. Some operational routers had no common authentication dependency. | Server-validated sessions and API guard |
| Deployment | Next.js and FastAPI setup documented. Baseline did not establish a verified hosted configuration. | Local readiness, schema procedures, staging |
| Data | SQLAlchemy models with MySQL connection and silent local SQLite fallback. Startup could create schema and start simulated IoT. | Explicit production environment and safe defaults |
| Warehouse | Inventory, products, risk, forecasting, 3D, reporting, and IoT code exists. Browser and new API tests still need to establish what runs under the new guard. | Verify each baseline module before expanding it |
| Intelligence | 132 executive-brain tests passed. The assistant could generate mock operational figures when the provider was unavailable. Forecast and YOLO assets exist in Git. | Bounded reads from SQL and explicit availability |
| Roles | Global admin, manager, and staff roles. Warehouse entities exist without consistent per-user organization assignments. | Restrict rollout to one operational tenant until isolation is verified |
| Build | Initial Turbopack run on Windows inferred a parent workspace and a CSS subprocess exited. Webpack compiled the application. | Set app root and document tested build command |
| Lint | Baseline aggregated 462 ESLint errors and 117 warnings. | Keep new work scoped and track remaining regression debt |
