# BlueMoon Travels

The active customer application is the React/Vite project in `frontend/`.
The FastAPI service in `backend/` uses Supabase for authentication and
PostgreSQL. Render hosts the API; Vercel builds and serves the frontend.

## Local development

- API setup, Supabase migration, and deployment: see [backend/README.md](backend/README.md).
- Frontend: copy `frontend/.env.example` to `frontend/.env.development.local`,
  then run `npm ci && npm run dev -- --port 5173` from `frontend/`.
- The local frontend API URL is `http://127.0.0.1:8008`; start the API with
  the instructions in `backend/README.md`.

The API is not ready to serve live data until Supabase credentials are set and
`backend/supabase/migrations/0001_bluemoon.sql` has been applied. PayHero
checkout is disabled until the merchant API and signed callback flow are
implemented and verified.

To publish the 25 Kenya and 25 international sample journeys, apply
`backend/supabase/migrations/0002_sample_catalog.sql` after `0001_bluemoon.sql`
in the intended Supabase project. The migration adds clearly marked,
enquiry-only sample listings and gallery records; all 50 optimized photos and
their CC0 source records are in
`frontend/public/assets/images/catalog/`. Sample prices are indicative, and the
booking API rejects sample packages.

## Deployments

- Vercel: the root `vercel.json` builds `frontend/`; set `VITE_API_URL` to the
  public Render API origin.
- Render: use the root `render.yaml` blueprint and set the Supabase variables
  in the Render dashboard.
- Keep Supabase server credentials out of Vercel and the browser.
