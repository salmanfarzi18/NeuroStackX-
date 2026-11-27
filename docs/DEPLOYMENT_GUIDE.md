# Deployment guide

## Development

Use Python 3.12 and Node.js 22. Create the Python virtual environment in a short path on Windows for Torch dependency filenames. Install `backend/requirements.txt` and use `npm ci` in `frontend`.

Start the backend from `backend` using `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`. Default development storage is SQLite. Recovery SMTP and schedules are opt-in.

From `frontend`, use `npm run dev -- --webpack` and open `http://localhost:3000`. For an optimized build, use `npm run build -- --webpack` followed by `npm run start`.

### Chennai quick-commerce demo

Set `DATABASE_MODE=sqlite` and `SQLITE_PATH` to a fresh SQLite file, then run `python -m app.seed` from `backend`. Optionally pass `--as-of YYYY-MM-DD` to fix the date for a repeatable demo. The seed creates 36 SKUs across fictional Adyar, Velachery, and Anna Nagar dark stores, with Indian rupee amounts. It rejects populated databases. Build the frontend with `NEXT_PUBLIC_WAREHOUSE_DEMO=true` to display the demo label.

The dataset includes 24 weeks of item-level sales, 14 days of forecasts, reconciled inventory and rack counts, batch expiry cases, pending replenishment reviews, a transfer request, and explicitly simulated chiller readings. Try a Jim Jam stock/expiry/demand lookup, a warehouse diagnosis, and a financial report for two completed months. Consumer order identifiers and delivery events are outside the current sales schema.

### Local language model

Run llama.cpp with a verified instruction-tuned GGUF file on the same computer as the API.

```powershell
llama-server --model "<path-to-model.gguf>" --alias smollm2-135m-instruct --host 127.0.0.1 --port 8013 --ctx-size 8192 --parallel 1
```

Set `NEUROSTACK_LOCAL_MODEL=smollm2-135m-instruct` in `backend/.env` or in the backend process environment, then start the API. Use the same alias on both services. The assistant uses the local endpoint for general chat when no saved provider setting exists or when the administrator selects `LOCAL`. Warehouse record lookups run through the application database. The explicit `OPENAI` setting requires a server-side API key. Start the local model server again after a restart before using general chat.

## Staging and production

Connect the GitHub repository to Vercel as a Next.js project with root directory `frontend` and build command `npm run build -- --webpack`. Set `NEUROSTACK_BACKEND_URL` to the HTTPS FastAPI base including `/api` and `NEUROSTACK_SITE_URL` to the canonical frontend origin. Keep production connected to the protected release branch. Give preview deployments their own backend and database when testing writes.

Deploy `backend/Dockerfile` from the repository root to a long-running Linux container host. Run one API worker because it also advances the warehouse simulator. Mount a writable persistent volume at `/data` for private reports, captures and model caches. Set `ENVIRONMENT=production`, a unique backend-only `SECRET_KEY`, and `CORS_ORIGINS` to the exact allowed frontend HTTPS origins. The frontend proxies `/service/*` to FastAPI. When the frontend proxy cannot upgrade WebSockets, set `NEXT_PUBLIC_NEUROSTACK_SOCKET_ORIGIN` to the backend HTTPS origin, without `/api`. The browser obtains a short-lived telemetry ticket from the authenticated same-origin API before connecting directly to FastAPI. The Warehouse OS can refresh snapshots over HTTP if its socket is unavailable.

Use a separate PostgreSQL database for each environment and keep the provider's TLS connection URL in the backend's `DATABASE_URL`. Warehouse OS uses the same database by default. Legacy MySQL deployments can keep their dedicated MySQL account and configure a separate PostgreSQL `WAREHOUSE_OS_DATABASE_URL`.

For an empty verified database run `python -m app.install_schema --empty-database`. To create the first owner, run `python -m app.create_admin <username> <email>` from a trusted backend console and enter the password at the private prompt. Do not run the development seed in production. For an existing installation, back up and review schema compatibility before applying the additive auth and inquiry tables with `python -m app.install_schema`. This tool does not alter legacy columns.

Configure SMTP and the public site URL for email recovery. Configure the chosen model and enable it only after reviewing operational data access. Install the existing trained assets at a verified path. Use one scheduled worker or a dedicated scheduler after verifying human approval settings.

### Gemini general chat

Check the API project's quota and billing tier in Google AI Studio. For a free-tier preview, leave billing disabled. Store `GEMINI_API_KEY` in the backend environment, select the available model with `GEMINI_MODEL` (default `gemini-3.1-flash-lite`), and set `NEUROSTACK_GEMINI_ENABLED=true` when ready. Restart the backend after changing its environment. The Gemini tab sends general conversation text to Google. The Warehouse tab looks up private records locally, and the report generator reads the database directly.

## Release checks and rollback

- Verify `/service/health`, HTTPS, secure cookies, form persistence, sign-in/out, permissions, recovery email, and hardware connections as applicable.
- Test a database restore on an isolated host. Back up private media and files separately from the database.
- Roll back the application images to the previous known release on failure. Keep additive tables until reviewed. If you rotate the signing key, plan for users to sign in again.
- Do not deploy shared demo credentials or enable demo mutations on production.
