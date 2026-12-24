# BlueMoon Travels API

FastAPI service for the BlueMoon Travels frontend. Supabase credentials stay on
the server; the browser only calls this API.

## Local development

1. Copy `.env.example` to `.env` and set the project URL and server-only secret
   key. The publishable key is optional for this server-side API.
2. In Supabase **Project Settings → Database → Connection string**, copy the
   URI for the `postgres` database role and put it in `SUPABASE_DB_URL` in
   `backend/.env`. This is the database password, not the Supabase API secret.
3. Apply and verify the schema from `backend/`:

   ```sh
   python scripts/apply_migration.py
   ```

   The migration preserves legacy booking/payment rows and adds the columns
   needed by this API. Existing bookings are not automatically assigned a
   package; their new `package_id` remains null until you map them.
   To publish 50 destinations (25 in Kenya and 25 international) and 51
   journey options, apply `supabase/migrations/0003_verified_travel_catalog.sql`
   in the Supabase SQL Editor after the base migration. The additional option
   is a fly-in Maasai Mara package alongside the road journey. The migration
   can replace the earlier sample catalog if `0002_sample_catalog.sql` was
   applied; it also works directly after the base migration. It unpublishes
   obsolete sample listings and publishes the supplied package rates.
   Enquiries still require availability and final arrangements to be confirmed
   by BlueMoon.
4. Install and start the API:

   ```sh
   python -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8008
   ```

5. Set `VITE_API_URL=http://127.0.0.1:8008` in the frontend's local
   `.env.development.local` and run `npm run dev -- --port 5173` from
   `frontend/`.

The API health endpoint is `/api/health`; interactive API documentation is
available at `/docs`.

## Public API

- `GET /api/v1/destinations`
- `GET /api/v1/destinations/{id-or-slug}`
- `GET /api/v1/packages`
- `GET /api/v1/packages/{id-or-slug}`
- `GET /api/v1/gallery`
- `GET /api/v1/testimonials`
- `POST /api/v1/contact`

Authenticated endpoints use Supabase Auth bearer tokens. Booking creation
calculates the price from the published package in the database; it never
accepts a frontend-supplied total.

The first administrator must be promoted manually after registering in Supabase
Auth, for example:

```sql
update public.profiles
set role = 'super_admin'
where email = 'your-admin-email@example.com';
```

The migration creates public image buckets. Until a protected media-upload API
is added, upload catalogue images through the Supabase dashboard and save their
public URLs in the corresponding records.

The sample catalog's optimized CC0 images are served from the frontend at
`/assets/images/catalog/`; `photo-sources.json` records each source, caption,
and license.

## Render and Vercel

The Render blueprint in the repository deploys `backend/` as a Python service.
Set `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`, and
`ALLOWED_ORIGINS` in Render's environment settings. Add the exact production
Vercel origin to `ALLOWED_ORIGINS`. Never put `SUPABASE_SECRET_KEY` or PayHero
credentials in Vercel/frontend variables.

`SUPABASE_DB_URL` is needed only by the one-time local migration script. Do not
add it to Render or Vercel.

In Vercel, set the public build variable `VITE_API_URL` to the Render API
origin, for example `https://blue-moon-travel-1.onrender.com`.

## Incomplete external configuration

Booking and catalogue APIs are implemented. PayHero STK Push and webhook
processing remain disabled until the merchant account, provider API contract,
and callback-verification details are configured and verified. Card and bank
payments are not simulated. Supabase migrations must be applied to the intended
project before the service can report database readiness.
