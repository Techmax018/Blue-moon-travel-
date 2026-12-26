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
   After the catalog migration, apply
   `supabase/migrations/0004_payhero_mpesa.sql` to add PayHero payment
   idempotency and verified-settlement functions. The local migration script
   applies only `0001_bluemoon.sql`.
4. Install and start the API:

   ```sh
   python -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8008
   ```

5. Set `VITE_API_URL=http://127.0.0.1:8008`,
   `VITE_SUPABASE_URL`, and `VITE_SUPABASE_PUBLISHABLE_KEY` in the frontend's
   local `.env.development.local`, then run `npm run dev -- --port 5173` from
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
It assigns the API to Render's paid `0.5c-512mb` plan so it stays running.
Render Free web services spin down after 15 minutes without traffic and can
take about a minute to wake; syncing this plan change may increase your Render
bill.
Set `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`, and
`ALLOWED_ORIGINS` in Render's environment settings. Add the exact production
Vercel origin to `ALLOWED_ORIGINS`. Never put `SUPABASE_SECRET_KEY` or PayHero
credentials in Vercel/frontend variables.

`SUPABASE_DB_URL` is needed only by the one-time local migration script. Do not
add it to Render or Vercel.

In Vercel, set the public build variables `VITE_API_URL` to the Render API
origin, `VITE_SUPABASE_URL` to the Supabase project URL, and
`VITE_SUPABASE_PUBLISHABLE_KEY` to the project's publishable key. These are
public frontend configuration values; never expose `SUPABASE_SECRET_KEY` or
PayHero credentials.

In Supabase **Authentication → URL Configuration**, set the Site URL to
`https://blue-moon-travel.vercel.app` and add
`https://blue-moon-travel.vercel.app/**` to the allowed Redirect URLs. Keep
localhost redirect URLs only if they are needed for local development.

## PayHero M-Pesa checkout

Apply migration `0004_payhero_mpesa.sql` after the travel catalog migration.
Configure these variables in Render's backend service environment:

- `PAYHERO_BASIC_AUTH_TOKEN`: the newly rotated PayHero Basic Auth token. Do not
  reuse a token exposed in a screenshot or send credentials through chat.
- `PAYHERO_CHANNEL_ID`: the M-Pesa channel ID from PayHero's Payment Channels
  page; this is not the account ID.
- `PAYHERO_CALLBACK_URL`:
  `https://blue-moon-travel-1.onrender.com/api/v1/payments/callback`
- `PAYHERO_RETURN_URL`: `https://blue-moon-travel.vercel.app/payment`

The return URL is the customer-facing payment/status page; STK Push does not
redirect the browser. The booking page navigates there with the authenticated
booking ID. PayHero's callback is only a reconciliation signal: the API checks
the transaction status with PayHero and compares its transaction reference,
external booking reference, provider, amount, and KES currency before settling
the booking. A callback or browser message alone never marks a booking paid.
Never place PayHero credentials in Vercel or frontend environment variables.
Card and bank payments are not enabled.

Registration may require email verification, depending on Supabase Auth
settings. The traveler must verify the account and sign in before creating a
booking. Only published, non-sample package records from the live database are
eligible for checkout; built-in catalogue fallback entries remain browse-only.
