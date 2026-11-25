# Deployment guide

## Development

Use Python 3.12 and Node.js 22. Create the Python virtual environment in a short path on Windows for Torch dependency filenames. Install `backend/requirements.txt` and use `npm ci` in `frontend`.

Start the backend from `backend` using `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`. Default development storage is SQLite. To populate sample accounts and inventory, run `python -m app.seed` only against fresh isolated development data. Recovery SMTP and schedules are opt-in.

From `frontend`, use `npm run dev -- --webpack` and open `http://localhost:3000`. For an optimized build, use `npm run build -- --webpack` followed by `npm run start`.

## Staging and production

Run Next.js and FastAPI as separate services. Use a private connection to FastAPI where available and set `NEUROSTACK_BACKEND_URL` to the full backend API base including `/api` at frontend build and runtime. Set `NEUROSTACK_SITE_URL` to the canonical HTTPS origin. Add this origin to FastAPI `CORS_ORIGINS`; cookie-authenticated actions check it. The frontend delegates `/service/*` to the backend. Verify that hosting supports WebSocket upgrades over this route.

Set backend production environment, configured database account and signing material. Use a fresh approved MySQL database for staging. For an empty database use `python -m app.install_schema --empty-database`. For an existing deployment, back up and review schema compatibility before applying the three additive tables with `python -m app.install_schema`. This tool does not alter legacy columns.

Configure SMTP and the public site URL for email recovery. Configure the chosen model and enable it only after reviewing operational data access. Install the existing trained assets at a verified path. Use one scheduled worker or a dedicated scheduler after verifying human approval settings.

## Release checks and rollback

- Verify `/service/health`, HTTPS, secure cookies, form persistence, sign-in/out, permissions, recovery email, and hardware connections as applicable.
- Test a database restore on an isolated host. Back up private media and files separately from the database.
- Roll back the application images to the previous known release on failure. Keep additive tables until reviewed. If you rotate the signing key, plan for users to sign in again.
- Do not deploy shared demo credentials or enable demo mutations on production.
