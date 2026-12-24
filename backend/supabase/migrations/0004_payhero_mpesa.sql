begin;

alter table public.payments
  add column if not exists external_reference text;
alter table public.payments
  add column if not exists idempotency_key text;

create unique index if not exists payments_external_reference_uidx
  on public.payments (external_reference)
  where external_reference is not null;
create unique index if not exists payments_user_idempotency_key_uidx
  on public.payments (user_id, idempotency_key)
  where idempotency_key is not null;

create or replace function public.start_payhero_payment(
  p_booking_id uuid,
  p_user_id uuid,
  p_external_reference text,
  p_idempotency_key text
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  selected_booking public.bookings%rowtype;
  existing_payment public.payments%rowtype;
  created_payment public.payments%rowtype;
begin
  if p_booking_id is null or p_user_id is null
    or nullif(btrim(p_external_reference), '') is null
    or nullif(btrim(p_idempotency_key), '') is null
  then
    return jsonb_build_object('result', 'invalid_request');
  end if;

  perform pg_advisory_xact_lock(
    hashtextextended(p_user_id::text || ':' || p_idempotency_key, 0)
  );
  perform pg_advisory_xact_lock(hashtextextended(p_booking_id::text, 0));

  select * into existing_payment
  from public.payments
  where user_id = p_user_id and idempotency_key = p_idempotency_key;
  if found then
    if existing_payment.booking_id <> p_booking_id then
      return jsonb_build_object('result', 'invalid_request');
    end if;
    return jsonb_build_object('result', 'idempotent', 'payment', to_jsonb(existing_payment));
  end if;

  select booking.* into selected_booking
  from public.bookings as booking
  join public.packages as package on package.id = booking.package_id
  where booking.id = p_booking_id
    and booking.user_id = p_user_id
    and package.is_published
    and package.is_available
    and not package.is_sample
    and package.deleted_at is null
  for update of booking;
  if not found then
    return jsonb_build_object('result', 'not_found');
  end if;

  if selected_booking.currency <> 'KES'
    or selected_booking.total_price <= 0
    or selected_booking.total_price <> trunc(selected_booking.total_price)
    or selected_booking.status not in ('pending', 'awaiting_payment')
    or selected_booking.payment_status not in ('pending', 'failed', 'cancelled')
  then
    return jsonb_build_object('result', 'not_payable');
  end if;

  select * into existing_payment
  from public.payments
  where booking_id = p_booking_id and status in ('pending', 'processing')
  order by created_at desc
  limit 1;
  if found then
    return jsonb_build_object('result', 'already_open', 'payment', to_jsonb(existing_payment));
  end if;

  insert into public.payments (
    booking_id, user_id, provider, external_reference, idempotency_key,
    amount, currency, status
  )
  values (
    p_booking_id, p_user_id, 'payhero', p_external_reference, p_idempotency_key,
    selected_booking.total_price, selected_booking.currency, 'pending'
  )
  returning * into created_payment;

  update public.bookings
  set status = 'awaiting_payment', payment_status = 'processing', updated_at = now()
  where id = p_booking_id;

  return jsonb_build_object('result', 'created', 'payment', to_jsonb(created_payment));
end;
$$;

revoke all on function public.start_payhero_payment(uuid, uuid, text, text)
  from public, anon, authenticated;
grant execute on function public.start_payhero_payment(uuid, uuid, text, text)
  to service_role;

create or replace function public.fail_payhero_payment_attempt(
  p_external_reference text
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  selected_payment public.payments%rowtype;
  updated_payment public.payments%rowtype;
begin
  select * into selected_payment
  from public.payments
  where external_reference = p_external_reference
    and provider = 'payhero'
  for update;
  if not found then
    return jsonb_build_object('result', 'not_found');
  end if;
  if selected_payment.provider_reference is not null
    or selected_payment.status not in ('pending', 'processing')
  then
    return jsonb_build_object('result', 'verification_required');
  end if;

  update public.payments
  set status = 'failed', updated_at = now()
  where id = selected_payment.id
  returning * into updated_payment;

  update public.bookings
  set status = 'pending', payment_status = 'failed', updated_at = now()
  where id = selected_payment.booking_id
    and status <> 'confirmed'
    and payment_status <> 'successful'
    and not exists (
      select 1
      from public.payments as other_payment
      where other_payment.booking_id = selected_payment.booking_id
        and other_payment.id <> selected_payment.id
        and other_payment.status in ('pending', 'processing')
    );

  return jsonb_build_object('result', 'failed', 'payment', to_jsonb(updated_payment));
end;
$$;

revoke all on function public.fail_payhero_payment_attempt(text)
  from public, anon, authenticated;
grant execute on function public.fail_payhero_payment_attempt(text)
  to service_role;

create or replace function public.settle_verified_payhero_payment(
  p_external_reference text,
  p_provider_reference text,
  p_status text,
  p_amount numeric,
  p_event_id text,
  p_event_payload jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  selected_payment public.payments%rowtype;
  updated_payment public.payments%rowtype;
  inserted_events integer;
begin
  if p_status not in ('successful', 'failed', 'cancelled')
    or nullif(btrim(p_external_reference), '') is null
    or nullif(btrim(p_provider_reference), '') is null
    or nullif(btrim(p_event_id), '') is null
  then
    return jsonb_build_object('result', 'invalid_request');
  end if;

  select * into selected_payment
  from public.payments
  where external_reference = p_external_reference
  for update;
  if not found or selected_payment.provider <> 'payhero' then
    return jsonb_build_object('result', 'not_found');
  end if;
  if selected_payment.currency <> 'KES'
    or selected_payment.amount <> p_amount
    or (selected_payment.provider_reference is not null
      and selected_payment.provider_reference <> p_provider_reference)
  then
    return jsonb_build_object('result', 'verification_failed');
  end if;
  if selected_payment.status = 'successful' and p_status <> 'successful' then
    return jsonb_build_object('result', 'already_settled', 'payment', to_jsonb(selected_payment));
  end if;

  insert into public.payment_transactions (
    payment_id, provider_event_id, event_type, payload
  )
  values (
    selected_payment.id, p_event_id, p_status, coalesce(p_event_payload, '{}'::jsonb)
  )
  on conflict (provider_event_id) do nothing;

  get diagnostics inserted_events = row_count;
  if inserted_events = 0 then
    return jsonb_build_object('result', 'duplicate', 'payment', to_jsonb(selected_payment));
  end if;

  update public.payments
  set status = p_status,
      provider_reference = p_provider_reference,
      updated_at = now()
  where id = selected_payment.id
  returning * into updated_payment;

  if p_status = 'successful' then
    update public.bookings
    set status = 'confirmed', payment_status = 'successful', updated_at = now()
    where id = selected_payment.booking_id
      and payment_status <> 'successful';
  else
    update public.bookings
    set status = 'pending', payment_status = p_status, updated_at = now()
    where id = selected_payment.booking_id
      and status <> 'confirmed'
      and payment_status <> 'successful'
      and not exists (
        select 1
        from public.payments as other_payment
        where other_payment.booking_id = selected_payment.booking_id
          and other_payment.id <> selected_payment.id
          and other_payment.status in ('pending', 'processing')
      );
  end if;

  return jsonb_build_object('result', 'settled', 'payment', to_jsonb(updated_payment));
end;
$$;

revoke all on function public.settle_verified_payhero_payment(text, text, text, numeric, text, jsonb)
  from public, anon, authenticated;
grant execute on function public.settle_verified_payhero_payment(text, text, text, numeric, text, jsonb)
  to service_role;

commit;
