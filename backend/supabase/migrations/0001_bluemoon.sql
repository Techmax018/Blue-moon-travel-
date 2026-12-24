create extension if not exists pgcrypto;

create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null,
  full_name text not null default '',
  phone text,
  role text not null default 'customer'
    check (role in ('super_admin', 'admin', 'staff', 'customer')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.destinations (
  id uuid primary key default gen_random_uuid(),
  slug text not null unique,
  name text not null,
  description text not null default '',
  country text not null,
  category text not null default 'Destination',
  location text,
  city text,
  hero_image_url text,
  gallery_images text[] not null default '{}',
  is_published boolean not null default false,
  deleted_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.packages (
  id uuid primary key default gen_random_uuid(),
  destination_id uuid not null references public.destinations(id),
  slug text not null unique,
  name text not null,
  description text not null default '',
  category text not null default 'Travel',
  duration integer not null check (duration > 0),
  price numeric(12, 2) not null check (price >= 0),
  currency text not null default 'KES' check (currency ~ '^[A-Z]{3}$'),
  featured_image_url text,
  gallery_images text[] not null default '{}',
  itinerary jsonb not null default '[]'::jsonb,
  inclusions text[] not null default '{}',
  exclusions text[] not null default '{}',
  max_travelers integer not null default 20 check (max_travelers > 0),
  is_available boolean not null default true,
  is_featured boolean not null default false,
  is_published boolean not null default false,
  deleted_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.package_images (
  id uuid primary key default gen_random_uuid(),
  package_id uuid not null references public.packages(id) on delete cascade,
  storage_path text not null,
  alt_text text not null default '',
  sort_order integer not null default 0,
  created_at timestamptz not null default now(),
  unique (package_id, storage_path)
);

create table if not exists public.bookings (
  id uuid primary key default gen_random_uuid(),
  booking_reference text not null unique default ('BM-' || upper(replace(gen_random_uuid()::text, '-', ''))),
  reference text unique,
  user_id uuid not null references public.profiles(id),
  package_id uuid not null references public.packages(id),
  start_date date not null,
  end_date date not null,
  number_of_travelers integer not null check (number_of_travelers between 1 and 20),
  total_price numeric(12, 2) not null check (total_price >= 0),
  currency text not null check (currency ~ '^[A-Z]{3}$'),
  status text not null default 'pending'
    check (status in ('pending', 'awaiting_payment', 'confirmed', 'cancelled', 'completed', 'refunded')),
  payment_status text not null default 'pending'
    check (payment_status in ('pending', 'processing', 'successful', 'failed', 'cancelled', 'refunded')),
  special_requests text,
  idempotency_key text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (end_date >= start_date),
  unique (user_id, idempotency_key)
);

alter table public.bookings add column if not exists booking_reference text;
alter table public.bookings add column if not exists reference text;
alter table public.bookings add column if not exists package_id uuid;
alter table public.bookings add column if not exists idempotency_key text;
alter table public.bookings add column if not exists destination_id text;
alter table public.bookings add column if not exists destination_name text;
alter table public.bookings add column if not exists destination_location text;
alter table public.bookings add column if not exists total_amount_minor bigint;
alter table public.bookings alter column booking_reference
  set default ('BM-' || upper(replace(gen_random_uuid()::text, '-', '')));
alter table public.bookings alter column reference
  set default ('BM-' || upper(replace(gen_random_uuid()::text, '-', '')));

with reference_counts as (
  select id, reference, count(*) over (partition by reference) as reference_count
  from public.bookings
)
update public.bookings as booking
set booking_reference = case
  when reference_counts.reference is not null and reference_counts.reference_count = 1
    then reference_counts.reference
  else 'BM-' || upper(replace(gen_random_uuid()::text, '-', ''))
end
from reference_counts
where booking.id = reference_counts.id
  and (booking.booking_reference is null or btrim(booking.booking_reference) = '');

with ranked_keys as (
  select
    id,
    row_number() over (partition by user_id, idempotency_key order by created_at, id) as duplicate_number
  from public.bookings
)
update public.bookings as booking
set idempotency_key = 'legacy-' || booking.id::text
from ranked_keys
where booking.id = ranked_keys.id
  and (
    booking.idempotency_key is null
    or btrim(booking.idempotency_key) = ''
    or ranked_keys.duplicate_number > 1
  );

alter table public.bookings alter column booking_reference set not null;
alter table public.bookings alter column idempotency_key set not null;
create unique index if not exists bookings_booking_reference_uidx
  on public.bookings (booking_reference);
create unique index if not exists bookings_user_idempotency_key_uidx
  on public.bookings (user_id, idempotency_key);

do $$
begin
  if not exists (
    select 1
    from pg_constraint
    where conrelid = 'public.bookings'::regclass
      and conname = 'bookings_package_id_fkey'
  ) then
    alter table public.bookings
      add constraint bookings_package_id_fkey
      foreign key (package_id) references public.packages(id);
  end if;
end;
$$;

create table if not exists public.booking_travelers (
  id uuid primary key default gen_random_uuid(),
  booking_id uuid not null references public.bookings(id) on delete cascade,
  full_name text not null,
  email text,
  phone text,
  created_at timestamptz not null default now()
);

create table if not exists public.payments (
  id uuid primary key default gen_random_uuid(),
  booking_id uuid not null references public.bookings(id),
  user_id uuid not null references public.profiles(id),
  provider text not null,
  provider_reference text unique,
  amount numeric(12, 2) not null check (amount > 0),
  currency text not null check (currency ~ '^[A-Z]{3}$'),
  status text not null default 'pending'
    check (status in ('pending', 'processing', 'successful', 'failed', 'cancelled', 'refunded')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

alter table public.payments add column if not exists user_id uuid;
alter table public.payments add column if not exists amount numeric(12, 2);
alter table public.payments add column if not exists amount_minor bigint;

update public.payments as payment
set user_id = booking.user_id
from public.bookings as booking
where payment.booking_id = booking.id
  and payment.user_id is null;

update public.payments
set amount = amount_minor::numeric / 100
where amount is null and amount_minor is not null;

create table if not exists public.payment_transactions (
  id uuid primary key default gen_random_uuid(),
  payment_id uuid not null references public.payments(id) on delete cascade,
  provider_event_id text not null unique,
  event_type text not null,
  payload jsonb not null default '{}'::jsonb,
  received_at timestamptz not null default now()
);

create table if not exists public.gallery (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  description text not null default '',
  image_url text not null,
  category text,
  destination_id uuid references public.destinations(id),
  is_published boolean not null default false,
  deleted_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.testimonials (
  id uuid primary key default gen_random_uuid(),
  customer_name text not null,
  quote text not null,
  location text,
  rating smallint check (rating between 1 and 5),
  is_published boolean not null default false,
  deleted_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.contact_messages (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  email text not null,
  phone text,
  message text not null,
  destination_id uuid references public.destinations(id),
  status text not null default 'new' check (status in ('new', 'in_progress', 'closed')),
  created_at timestamptz not null default now()
);

create table if not exists public.notifications (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  title text not null,
  message text not null,
  read_at timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.site_settings (
  key text primary key,
  value jsonb not null,
  is_public boolean not null default false,
  updated_at timestamptz not null default now()
);

create table if not exists public.audit_logs (
  id bigint generated always as identity primary key,
  actor_id uuid references public.profiles(id),
  action text not null,
  resource_type text not null,
  resource_id text,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create index if not exists destinations_published_idx on public.destinations (is_published, created_at desc) where deleted_at is null;
create index if not exists packages_public_idx on public.packages (is_published, is_available, is_featured, created_at desc) where deleted_at is null;
create index if not exists packages_destination_idx on public.packages (destination_id);
create index if not exists bookings_user_created_idx on public.bookings (user_id, created_at desc);
create index if not exists bookings_package_dates_idx on public.bookings (package_id, start_date, end_date);
create index if not exists payments_user_created_idx on public.payments (user_id, created_at desc);
create index if not exists gallery_published_idx on public.gallery (is_published, created_at desc) where deleted_at is null;
create index if not exists testimonials_published_idx on public.testimonials (is_published, created_at desc) where deleted_at is null;
create index if not exists contact_messages_status_idx on public.contact_messages (status, created_at desc);
create index if not exists notifications_user_created_idx on public.notifications (user_id, created_at desc);

create or replace function public.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = public, auth
as $$
begin
  insert into public.profiles (id, email, full_name)
  values (
    new.id,
    coalesce(new.email, ''),
    coalesce(new.raw_user_meta_data ->> 'full_name', '')
  )
  on conflict (id) do update
  set email = excluded.email, updated_at = now();
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
after insert or update of email on auth.users
for each row execute procedure public.handle_new_auth_user();

insert into public.profiles (id, email, full_name)
select
  id,
  coalesce(email, ''),
  coalesce(raw_user_meta_data ->> 'full_name', '')
from auth.users
on conflict (id) do update
set email = excluded.email, updated_at = now();

create or replace function public.has_staff_role()
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1 from public.profiles
    where id = auth.uid() and role in ('super_admin', 'admin', 'staff')
  );
$$;

create or replace function public.has_admin_role()
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1 from public.profiles
    where id = auth.uid() and role in ('super_admin', 'admin')
  );
$$;

create or replace function public.create_travel_booking(
  p_user_id uuid,
  p_package_id uuid,
  p_start_date date,
  p_end_date date,
  p_travelers jsonb,
  p_special_requests text,
  p_idempotency_key text
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  selected_package public.packages%rowtype;
  selected_destination public.destinations%rowtype;
  created_booking public.bookings%rowtype;
  traveler_count integer;
  booking_reference_value text := 'BM-' || upper(replace(gen_random_uuid()::text, '-', ''));
begin
  if p_user_id is null or jsonb_typeof(p_travelers) <> 'array' then
    raise exception 'Invalid booking details';
  end if;
  traveler_count := jsonb_array_length(p_travelers);
  if traveler_count < 1 or traveler_count > 20 or p_end_date < p_start_date then
    raise exception 'Invalid travel dates or traveler count';
  end if;

  select * into selected_package
  from public.packages
  where id = p_package_id and is_published and is_available and deleted_at is null
  for update;
  if not found then
    raise exception 'Package is not available';
  end if;
  if traveler_count > selected_package.max_travelers then
    raise exception 'Traveler count exceeds package limit';
  end if;

  select * into selected_destination
  from public.destinations
  where id = selected_package.destination_id;
  if not found then
    raise exception 'Package destination is missing';
  end if;

  insert into public.bookings (
    booking_reference, reference, user_id, package_id, destination_id, destination_name,
    destination_location, start_date, end_date, number_of_travelers, total_price,
    total_amount_minor, currency, special_requests, idempotency_key, status, payment_status
  )
  values (
    booking_reference_value, booking_reference_value, p_user_id, p_package_id,
    selected_package.destination_id::text, selected_destination.name,
    coalesce(selected_destination.location, selected_destination.city, selected_destination.country),
    p_start_date, p_end_date, traveler_count, selected_package.price * traveler_count,
    round(selected_package.price * traveler_count * 100)::bigint, selected_package.currency,
    p_special_requests, p_idempotency_key, 'pending', 'pending'
  )
  on conflict (user_id, idempotency_key) do update
    set idempotency_key = excluded.idempotency_key
  returning * into created_booking;

  if not exists (
    select 1 from public.booking_travelers
    where booking_id = created_booking.id
  ) then
    insert into public.booking_travelers (booking_id, full_name, email, phone)
    select created_booking.id, traveler.full_name, traveler.email, traveler.phone
    from jsonb_to_recordset(p_travelers) as traveler(full_name text, email text, phone text);
  end if;

  return jsonb_build_object(
    'id', created_booking.id,
    'booking_reference', created_booking.booking_reference,
    'package_id', created_booking.package_id,
    'start_date', created_booking.start_date,
    'end_date', created_booking.end_date,
    'number_of_travelers', created_booking.number_of_travelers,
    'total_price', created_booking.total_price,
    'currency', created_booking.currency,
    'status', created_booking.status,
    'payment_status', created_booking.payment_status
  );
end;
$$;

revoke all on function public.create_travel_booking(uuid, uuid, date, date, jsonb, text, text) from public, anon, authenticated;
grant execute on function public.create_travel_booking(uuid, uuid, date, date, jsonb, text, text) to service_role;

do $$
declare
  table_name text;
begin
  foreach table_name in array array[
    'profiles', 'destinations', 'packages', 'package_images', 'bookings',
    'booking_travelers', 'payments', 'payment_transactions', 'gallery',
    'testimonials', 'contact_messages', 'notifications', 'site_settings', 'audit_logs'
  ]
  loop
    execute format('alter table public.%I enable row level security', table_name);
  end loop;
end;
$$;

drop policy if exists "profiles_read_own" on public.profiles;
create policy "profiles_read_own" on public.profiles for select to authenticated using (id = auth.uid() or public.has_staff_role());
drop policy if exists "destinations_public_read" on public.destinations;
create policy "destinations_public_read" on public.destinations for select to anon, authenticated using (is_published and deleted_at is null);
drop policy if exists "destinations_admin_all" on public.destinations;
create policy "destinations_admin_all" on public.destinations for all to authenticated using (public.has_admin_role()) with check (public.has_admin_role());

drop policy if exists "packages_public_read" on public.packages;
create policy "packages_public_read" on public.packages for select to anon, authenticated using (is_published and is_available and deleted_at is null);
drop policy if exists "packages_admin_all" on public.packages;
create policy "packages_admin_all" on public.packages for all to authenticated using (public.has_admin_role()) with check (public.has_admin_role());

drop policy if exists "package_images_public_read" on public.package_images;
create policy "package_images_public_read" on public.package_images for select to anon, authenticated
using (exists (select 1 from public.packages p where p.id = package_id and p.is_published and p.is_available and p.deleted_at is null));
drop policy if exists "package_images_admin_all" on public.package_images;
create policy "package_images_admin_all" on public.package_images for all to authenticated using (public.has_admin_role()) with check (public.has_admin_role());

drop policy if exists "bookings_read_own" on public.bookings;
create policy "bookings_read_own" on public.bookings for select to authenticated using (user_id = auth.uid() or public.has_staff_role());
drop policy if exists "bookings_admin_update" on public.bookings;
create policy "bookings_admin_update" on public.bookings for update to authenticated using (public.has_staff_role()) with check (public.has_staff_role());

drop policy if exists "travelers_read_own_booking" on public.booking_travelers;
create policy "travelers_read_own_booking" on public.booking_travelers for select to authenticated
using (exists (select 1 from public.bookings b where b.id = booking_id and (b.user_id = auth.uid() or public.has_staff_role())));
drop policy if exists "travelers_admin_all" on public.booking_travelers;
create policy "travelers_admin_all" on public.booking_travelers for all to authenticated using (public.has_staff_role()) with check (public.has_staff_role());

drop policy if exists "payments_read_own" on public.payments;
create policy "payments_read_own" on public.payments for select to authenticated using (user_id = auth.uid() or public.has_staff_role());
drop policy if exists "payments_admin_all" on public.payments;
create policy "payments_admin_all" on public.payments for all to authenticated using (public.has_staff_role()) with check (public.has_staff_role());

drop policy if exists "payment_events_read_own" on public.payment_transactions;
create policy "payment_events_read_own" on public.payment_transactions for select to authenticated
using (exists (select 1 from public.payments p where p.id = payment_id and (p.user_id = auth.uid() or public.has_staff_role())));
drop policy if exists "payment_events_admin_all" on public.payment_transactions;
create policy "payment_events_admin_all" on public.payment_transactions for all to authenticated using (public.has_staff_role()) with check (public.has_staff_role());

drop policy if exists "gallery_public_read" on public.gallery;
create policy "gallery_public_read" on public.gallery for select to anon, authenticated using (is_published and deleted_at is null);
drop policy if exists "gallery_admin_all" on public.gallery;
create policy "gallery_admin_all" on public.gallery for all to authenticated using (public.has_admin_role()) with check (public.has_admin_role());

drop policy if exists "testimonials_public_read" on public.testimonials;
create policy "testimonials_public_read" on public.testimonials for select to anon, authenticated using (is_published and deleted_at is null);
drop policy if exists "testimonials_admin_all" on public.testimonials;
create policy "testimonials_admin_all" on public.testimonials for all to authenticated using (public.has_admin_role()) with check (public.has_admin_role());

drop policy if exists "contact_staff_read" on public.contact_messages;
create policy "contact_staff_read" on public.contact_messages for select to authenticated using (public.has_staff_role());
drop policy if exists "contact_staff_update" on public.contact_messages;
create policy "contact_staff_update" on public.contact_messages for update to authenticated using (public.has_staff_role()) with check (public.has_staff_role());

drop policy if exists "notifications_read_own" on public.notifications;
create policy "notifications_read_own" on public.notifications for select to authenticated using (user_id = auth.uid() or public.has_staff_role());
drop policy if exists "notifications_admin_all" on public.notifications;
create policy "notifications_admin_all" on public.notifications for all to authenticated using (public.has_staff_role()) with check (public.has_staff_role());

drop policy if exists "public_site_settings_read" on public.site_settings;
create policy "public_site_settings_read" on public.site_settings for select to anon, authenticated using (is_public);
drop policy if exists "site_settings_admin_all" on public.site_settings;
create policy "site_settings_admin_all" on public.site_settings for all to authenticated using (public.has_admin_role()) with check (public.has_admin_role());

drop policy if exists "audit_admin_read" on public.audit_logs;
create policy "audit_admin_read" on public.audit_logs for select to authenticated using (public.has_admin_role());

drop trigger if exists set_profiles_updated_at on public.profiles;
create trigger set_profiles_updated_at before update on public.profiles for each row execute procedure public.set_updated_at();
drop trigger if exists set_destinations_updated_at on public.destinations;
create trigger set_destinations_updated_at before update on public.destinations for each row execute procedure public.set_updated_at();
drop trigger if exists set_packages_updated_at on public.packages;
create trigger set_packages_updated_at before update on public.packages for each row execute procedure public.set_updated_at();
drop trigger if exists set_bookings_updated_at on public.bookings;
create trigger set_bookings_updated_at before update on public.bookings for each row execute procedure public.set_updated_at();
drop trigger if exists set_payments_updated_at on public.payments;
create trigger set_payments_updated_at before update on public.payments for each row execute procedure public.set_updated_at();

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values
  ('destinations', 'destinations', true, 10485760, array['image/jpeg','image/png','image/webp']),
  ('packages', 'packages', true, 10485760, array['image/jpeg','image/png','image/webp']),
  ('gallery', 'gallery', true, 10485760, array['image/jpeg','image/png','image/webp']),
  ('testimonials', 'testimonials', true, 10485760, array['image/jpeg','image/png','image/webp'])
on conflict (id) do nothing;

drop policy if exists "public_read_travel_images" on storage.objects;
create policy "public_read_travel_images" on storage.objects for select to anon, authenticated
using (bucket_id in ('destinations', 'packages', 'gallery', 'testimonials'));
drop policy if exists "staff_manage_travel_images" on storage.objects;
create policy "staff_manage_travel_images" on storage.objects for all to authenticated
using (bucket_id in ('destinations', 'packages', 'gallery', 'testimonials') and public.has_staff_role())
with check (bucket_id in ('destinations', 'packages', 'gallery', 'testimonials') and public.has_staff_role());

notify pgrst, 'reload schema';
