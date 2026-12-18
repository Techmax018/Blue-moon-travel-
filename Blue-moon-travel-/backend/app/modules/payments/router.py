from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field

from app.core.dependencies import CurrentUserDep, DatabaseDep


router = APIRouter(prefix="/payments", tags=["payments"])
compat_router = APIRouter(prefix="/api/mpesa", tags=["legacy payment compatibility"])


class PaymentInitializationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    booking_id: UUID = Field(alias="bookingId")
    phone_number: str = Field(alias="phoneNumber", min_length=9, max_length=16)


async def _provider_not_configured(
    payload: PaymentInitializationRequest,
    database,
    user: dict[str, Any],
) -> None:
    booking_response = await (
        database.table("bookings")
        .select("id")
        .eq("id", str(payload.booking_id))
        .eq("user_id", user["id"])
        .maybe_single()
        .execute()
    )
    if booking_response.data is None:
        raise HTTPException(status_code=404, detail="Booking not found.")
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Payment provider is not configured. No payment was initiated.",
    )


@router.post("/initialize", status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
@compat_router.post("/initiate", status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
async def initialize_payment(
    payload: PaymentInitializationRequest,
    database: DatabaseDep,
    user: CurrentUserDep,
) -> None:
    await _provider_not_configured(payload, database, user)


@router.get("/{booking_id}")
@compat_router.get("/status/{booking_id}")
async def payment_status(
    booking_id: str,
    user: CurrentUserDep,
) -> None:
    try:
        UUID(booking_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Payment not found.")
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Payment status is unavailable until a provider is configured.",
    )


@compat_router.post("/callback")
async def payment_callback_not_configured(request: Request) -> None:
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Payment callback processing is not configured.",
    )
