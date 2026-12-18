# BlueMoon Travels

BlueMoon Travels is a React/Vite travel frontend backed by a FastAPI API and Supabase Postgres. Bookings require a signed-in customer account. Payment processing is intentionally disabled until PayHero is configured and verified.

## Local setup

### 1. Configure Supabase

Create a Supabase project and apply [`supabase/migrations/202612180001_initial_schema.sql`](./supabase/migrations/202612180001_initial_schema.sql) in the Supabase SQL Editor (or with the Supabase CLI). This creates the account, session, booking, and payment tables, enables row-level security, and grants database access only to the backend service role.

Copy `.env.example` to `.env`, then set:

- `SUPABASE_URL` — the project URL from Supabase.
- `SUPABASE_SECRET_KEY` — the server-only Supabase secret key. Never use this key in `VITE_*` variables, frontend code, or source control. The backend also accepts the legacy `SUPABASE_SERVICE_ROLE_KEY` variable name.
- `JWT_SECRET` — a random secret of at least 32 characters.

Keep `.env` local; it is ignored by Git.

### 2. Install and start the API

Python 3.14 is configured for the backend. From the repository root:

```bash
npm install
python3.14 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
npm start
```

For development with automatic reload:

```bash
npm run dev
```

On Windows, create the environment with `py -3.14 -m venv .venv`; the npm scripts select `.venv\Scripts\python.exe`.

The API listens on port `5000` by default. `PORT` can override it.

### 3. Start the frontend

In another terminal:

```bash
npm run web:dev
```

The frontend reads `VITE_API_BASE_URL` (default: `http://localhost:5000`). Build and preview it with `npm run web:build` and `npm run web:preview`.

## API overview

- `GET /api/health` — liveness check; does not require Supabase.
- `GET /api/ready` — readiness check; requires the Supabase health RPC.
- `GET /api/docs` — interactive API docs outside production.
- `GET /api/v1/destinations` — curated catalog and category/scope filters.
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me` — account sessions.
- `POST /api/v1/bookings`, `GET /api/v1/bookings`, `GET /api/v1/bookings/{id}`, `POST /api/v1/bookings/{id}/cancel` — customer-owned bookings.
- `POST /api/v1/payments/initialize` and `GET /api/v1/payments/{booking_id}` — payment API placeholders; respond unavailable until a provider is configured.

The API calculates booking amounts from the shared catalog and uses a database uniqueness constraint for idempotent retries. The migration creates new Supabase tables; it does not migrate or import any old MongoDB data.

## Payments and deployment

M-Pesa, card, PayPal, and bank transfer are not active. The checkout must not be presented as paid or successful until a payment provider is integrated and its callbacks are verified. Add future PayHero credentials through local environment variables or the deployment secret manager—never commit or paste secrets into source files or chat.

The backend expects the Vercel environment variable names `SUPABASE_URL`, `SUPABASE_SECRET_KEY` (or the legacy `SUPABASE_SERVICE_ROLE_KEY`), and `JWT_SECRET`. Redeploy the backend after setting/changing them. For the frontend deployment, use the repository root as the Vercel Root Directory; the root `vercel.json` overrides an incorrect preset, builds Vite into `dist`, and falls back to `index.html` for React Router routes. Configure its API URL using `VITE_API_BASE_URL`. Deploy the API as a separate Vercel project with the project root set to `backend` (FastAPI entrypoint: `app/main.py`); also set `APP_ENV=production`, `COOKIE_SECURE=true`, `CORS_ORIGINS`, and `COOKIE_SAMESITE=none` when frontend and API are on different sites. The backend's `backend/vercel.json` configures the API function duration. Verify `/api/ready`, registration, and booking persistence on a preview deployment before enabling production traffic.

## Project layout

- `src/` — React application, API client, account flow, and travel UI.
- `data/destinations.json` — shared catalog source for frontend and API.
- `backend/app/` — FastAPI application and API modules.
- `backend/tests/` — focused API, authentication, and booking tests.
- `supabase/migrations/` — SQL schema applied to the Supabase project.
- `backend/` legacy JavaScript files are retained for reference and are not launched by the current npm scripts.

If any credential was previously committed to Git, rotate it even though `.env` is now ignored and removed from the Git index.
