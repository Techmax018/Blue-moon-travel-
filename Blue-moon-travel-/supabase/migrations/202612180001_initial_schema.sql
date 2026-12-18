create table if not exists public.users (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(btrim(name)) between 2 and 100),
  email text not null,
  password_hash text not null,
  role text not null default 'customer' check (role in ('customer', 'admin')),
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create unique index if not exists users_email_unique
  on public.users (lower(email));

create table if not exists public.sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  token_hash text not null unique,
  created_at timestamptz not null default now(),
  expires_at timestamptz not null,
  revoked_at timestamptz
);

create index if not exists sessions_user_active
  on public.sessions (user_id, expires_at)
  where revoked_at is null;

create table if not exists public.bookings (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete restrict,
  reference text not null unique,
  destination_id text not null,
  destination_name text not null,
  destination_location text not null,
  start_date date not null,
  end_date date not null,
  number_of_travelers integer not null check (number_of_travelers between 1 and 20),
  total_price numeric(14, 2) not null check (total_price >= 0),
  total_amount_minor bigint not null check (total_amount_minor >= 0),
  currency text not null check (char_length(currency) = 3),
  status text not null default 'pending'
    check (status in ('pending', 'confirmed', 'cancelled', 'completed')),
  payment_status text not null default 'unpaid'
    check (payment_status in ('unpaid', 'pending', 'paid', 'failed', 'cancelled', 'refunded')),
  special_requests text,
  idempotency_key text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (end_date > start_date),
  unique (user_id, idempotency_key)
);

create index if not exists bookings_user_created
  on public.bookings (user_id, created_at desc);

create table if not exists public.payments (
  id uuid primary key default gen_random_uuid(),
  booking_id uuid not null references public.bookings(id) on delete restrict,
  provider text not null,
  provider_reference text unique,
  amount_minor bigint not null check (amount_minor >= 0),
  currency text not null check (char_length(currency) = 3),
  status text not null check (status in ('pending', 'succeeded', 'failed', 'cancelled', 'refunded')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists payments_booking_created
  on public.payments (booking_id, created_at desc);

alter table public.users enable row level security;
alter table public.sessions enable row level security;
alter table public.bookings enable row level security;
alter table public.payments enable row level security;

revoke all on public.users, public.sessions, public.bookings, public.payments
  from anon, authenticated;
grant usage on schema public to service_role;
grant all on public.users, public.sessions, public.bookings, public.payments
  to service_role;

create or replace function public.api_health_check()
returns boolean
language sql
stable
set search_path = public
as $$
  select true;
$$;

revoke all on function public.api_health_check() from public, anon, authenticated;
grant execute on function public.api_health_check() to service_role;
