# BlueMoon Travels API

The active backend is a FastAPI application in `app/main.py`, using the Supabase async client to access Supabase Postgres. The older JavaScript/Express modules in this directory are retained for reference and are not used by the current npm scripts.

## Local development

Apply `../supabase/migrations/202612180001_initial_schema.sql` to the Supabase project. From the repository root:

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
npm start
```

Set `SUPABASE_URL`, `SUPABASE_SECRET_KEY` (or legacy `SUPABASE_SERVICE_ROLE_KEY`), and a `JWT_SECRET` of at least 32 characters in the root `.env`. The Supabase secret key is server-only and must never be exposed to the frontend. The API listens on port `5000` unless `PORT` is set. Use `npm run dev` for reload mode.

## Routes

- `GET /api/health` and `GET /api/ready`
- `GET /api/v1/destinations` and `GET /api/v1/destinations/{destination_id}`
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`
- `POST /api/v1/bookings`, `GET /api/v1/bookings`, `GET /api/v1/bookings/{booking_id}`, `POST /api/v1/bookings/{booking_id}/cancel`
- `POST /api/v1/payments/initialize` and `GET /api/v1/payments/{booking_id}` are disabled placeholders until a provider is integrated.

The catalog is read from `../data/destinations.json`. Database endpoints return `503` until the Supabase connection and `api_health_check` RPC are available. The SQL migration creates the schema and constraints; it does not import old MongoDB data.

## Vercel

Create a separate Vercel project with this `backend/` directory as its root. Vercel detects the FastAPI application at `app/main.py`; `vercel.json` applies the configured function duration. Configure `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `JWT_SECRET`, and the production frontend origin in Vercel's environment settings, then redeploy. Do not expose the Supabase secret key as a `VITE_*` variable.

## Tests

```bash
.venv/bin/python -m pip install -r backend/requirements-dev.txt
PYTHONPATH=backend .venv/bin/python -m pytest backend/tests
```

Tests use a fake Supabase client and do not require production credentials.
