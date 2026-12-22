# Frontend and API integration

The Vite application uses `frontend/src/services/api.js`. In local development,
`frontend/.env.development.local` should set `VITE_API_URL` to
`http://127.0.0.1:8008`. In Vercel, set the same variable to the Render API
origin. The browser never receives the Supabase service-role/secret key.

## API routes

- Public catalog: `GET /api/v1/destinations`, `GET /api/v1/packages`
- Public stories: `GET /api/v1/testimonials`, `GET /api/v1/gallery`
- Enquiries: `POST /api/v1/contact`
- Customer auth: `POST /api/v1/auth/register`, `POST /api/v1/auth/login`,
  `GET /api/v1/auth/me`
- Customer bookings: `POST /api/v1/bookings`,
  `GET /api/v1/bookings/me`, `GET /api/v1/bookings/{reference}`
- Admin: `/api/v1/admin/*` (requires a database-assigned admin/staff role)

Booking creation requires a verified Supabase bearer token and an
`Idempotency-Key`. The server retrieves package pricing from Supabase; it
rejects client-supplied totals. The booking request expects a package UUID,
travel dates, traveler records, and optional special requests.

`POST /api/v1/payments/initiate` intentionally returns `503` until the PayHero
merchant integration and callback signature verification have been verified.
Do not treat an enquiry, browser redirect, or payment initiation as a confirmed
booking.

See [backend/README.md](backend/README.md) for local setup, schema migration,
Render environment configuration, and administrator bootstrap.
