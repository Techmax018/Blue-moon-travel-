import secrets
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from postgrest.exceptions import APIError
from supabase import AsyncClient

from app.modules.bookings.schemas import BookingCreate
from app.modules.catalog.service import get_destination


def serialize_booking(booking: dict[str, Any]) -> dict[str, Any]:
    amount_minor = int(booking["total_amount_minor"])
    start_date = booking["start_date"]
    end_date = booking["end_date"]
    created_at = booking.get("created_at")
    return {
        "bookingId": str(booking["id"]),
        "reference": booking["reference"],
        "destinationId": booking["destination_id"],
        "destinationName": booking["destination_name"],
        "location": booking["destination_location"],
        "startDate": start_date.isoformat()
        if isinstance(start_date, date)
        else str(start_date),
        "endDate": end_date.isoformat()
        if isinstance(end_date, date)
        else str(end_date),
        "numberOfTravelers": booking["number_of_travelers"],
        "totalPrice": float(Decimal(amount_minor) / Decimal(100)),
        "totalAmountMinor": amount_minor,
        "currency": booking["currency"],
        "status": booking["status"],
        "paymentStatus": booking["payment_status"],
        "createdAt": created_at.isoformat()
        if isinstance(created_at, datetime)
        else created_at,
    }


def _matches_request(booking: dict[str, Any], data: BookingCreate) -> bool:
    return (
        booking.get("destination_id") == data.destination_id
        and str(booking.get("start_date"))[:10] == data.start_date.isoformat()
        and str(booking.get("end_date"))[:10] == data.end_date.isoformat()
        and booking.get("number_of_travelers") == data.number_of_travelers
    )


async def _find_by_idempotency_key(
    database: AsyncClient,
    user_id: str,
    idempotency_key: str,
) -> dict[str, Any] | None:
    response = await (
        database.table("bookings")
        .select("*")
        .eq("user_id", user_id)
        .eq("idempotency_key", idempotency_key)
        .maybe_single()
        .execute()
    )
    return response.data


async def create_booking(
    database: AsyncClient,
    user: dict[str, Any],
    data: BookingCreate,
) -> tuple[dict[str, Any], bool]:
    destination = get_destination(data.destination_id)
    user_id = str(UUID(str(user["id"])))
    existing = await _find_by_idempotency_key(
        database,
        user_id,
        data.idempotency_key,
    )
    if existing is not None:
        if not _matches_request(existing, data):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency key was already used for a different booking.",
            )
        return existing, False

    unit_price = Decimal(str(destination["price"]))
    total_price = unit_price * data.number_of_travelers
    total_amount_minor_decimal = total_price * Decimal(100)
    if total_amount_minor_decimal != total_amount_minor_decimal.to_integral_value():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Destination price cannot be represented in the configured currency precision.",
        )

    now = datetime.now(timezone.utc).isoformat()
    booking = {
        "user_id": user_id,
        "reference": f"BM-{secrets.token_hex(5).upper()}",
        "destination_id": data.destination_id,
        "destination_name": destination["title"],
        "destination_location": destination["location"],
        "start_date": data.start_date.isoformat(),
        "end_date": data.end_date.isoformat(),
        "number_of_travelers": data.number_of_travelers,
        "total_price": str(total_price),
        "total_amount_minor": int(total_amount_minor_decimal),
        "currency": destination["currency"],
        "status": "pending",
        "payment_status": "unpaid",
        "special_requests": data.special_requests,
        "idempotency_key": data.idempotency_key,
        "created_at": now,
        "updated_at": now,
    }
    try:
        response = await (
            database.table("bookings")
            .insert(booking)
            .select("*")
            .single()
            .execute()
        )
    except APIError as error:
        if error.code != "23505":
            raise
        existing = await _find_by_idempotency_key(
            database,
            user_id,
            data.idempotency_key,
        )
        if existing is None:
            raise
        if not _matches_request(existing, data):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency key was already used for a different booking.",
            ) from None
        return existing, False
    return response.data, True


async def get_user_bookings(
    database: AsyncClient,
    user_id: str,
) -> list[dict[str, Any]]:
    response = await (
        database.table("bookings")
        .select("*")
        .eq("user_id", str(UUID(user_id)))
        .order("created_at", desc=True)
        .execute()
    )
    return [serialize_booking(item) for item in response.data]


async def get_user_booking(
    database: AsyncClient,
    user_id: str,
    booking_id: str,
) -> dict[str, Any]:
    try:
        normalized_id = str(UUID(booking_id))
    except ValueError:
        raise HTTPException(status_code=404, detail="Booking not found.") from None
    response = await (
        database.table("bookings")
        .select("*")
        .eq("id", normalized_id)
        .eq("user_id", str(UUID(user_id)))
        .maybe_single()
        .execute()
    )
    if response.data is None:
        raise HTTPException(status_code=404, detail="Booking not found.")
    return serialize_booking(response.data)


async def cancel_user_booking(
    database: AsyncClient,
    user_id: str,
    booking_id: str,
) -> dict[str, Any]:
    try:
        normalized_id = str(UUID(booking_id))
    except ValueError:
        raise HTTPException(status_code=404, detail="Booking not found.") from None
    normalized_user_id = str(UUID(user_id))
    response = await (
        database.table("bookings")
        .update(
            {
                "status": "cancelled",
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        .eq("id", normalized_id)
        .eq("user_id", normalized_user_id)
        .eq("status", "pending")
        .in_("payment_status", ["unpaid", "failed", "cancelled"])
        .select("*")
        .maybe_single()
        .execute()
    )
    if response.data is not None:
        return serialize_booking(response.data)

    existing = await (
        database.table("bookings")
        .select("id")
        .eq("id", normalized_id)
        .eq("user_id", normalized_user_id)
        .maybe_single()
        .execute()
    )
    if existing.data is None:
        raise HTTPException(status_code=404, detail="Booking not found.")
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="This booking can no longer be cancelled.",
    )
