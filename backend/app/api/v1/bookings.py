from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from httpx import HTTPError
from postgrest.exceptions import APIError

from app.core.database import get_supabase
from app.core.security import get_current_user
from app.schemas import BookingRequest

router = APIRouter()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingRequest,
    user=Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    if not idempotency_key or len(idempotency_key) > 100:
        raise HTTPException(status_code=400, detail="A valid Idempotency-Key header is required.")
    try:
        supabase = get_supabase()
        package_result = (
            supabase
            .table("packages")
            .select("is_sample")
            .eq("id", str(payload.package_id))
            .maybe_single()
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to verify the selected package.") from error
    if not package_result.data:
        raise HTTPException(status_code=404, detail="Package not found.")
    if package_result.data.get("is_sample"):
        raise HTTPException(
            status_code=409,
            detail="Sample packages cannot be booked. Contact the travel team for a current quote.",
        )
    try:
        result = supabase.rpc(
            "create_travel_booking",
            {
                "p_user_id": user["id"],
                "p_package_id": str(payload.package_id),
                "p_start_date": payload.start_date.isoformat(),
                "p_end_date": payload.end_date.isoformat(),
                "p_travelers": [traveler.model_dump(mode="json") for traveler in payload.travelers],
                "p_special_requests": payload.special_requests,
                "p_idempotency_key": idempotency_key,
            },
        ).execute()
    except (APIError, HTTPError) as error:
        raise HTTPException(
            status_code=400,
            detail="The booking could not be created. Confirm the package and travel dates, then try again.",
        ) from error
    if not result.data:
        raise HTTPException(status_code=503, detail="The booking service returned no booking.")
    booking = result.data[0] if isinstance(result.data, list) else result.data
    return {"success": True, "data": booking}


@router.get("/me")
def list_my_bookings(user=Depends(get_current_user)):
    try:
        result = (
            get_supabase()
            .table("bookings")
            .select("*, package:packages(name, slug, featured_image_url), travelers:booking_travelers(*)")
            .eq("user_id", user["id"])
            .order("created_at", desc=True)
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to load bookings.") from error
    return {"success": True, "count": len(result.data or []), "data": result.data or []}


@router.get("/{reference}")
def get_booking(reference: str, user=Depends(get_current_user)):
    try:
        query = (
            get_supabase()
            .table("bookings")
            .select("*, package:packages(name, slug, featured_image_url), travelers:booking_travelers(*)")
        )
        try:
            booking_id = str(UUID(reference))
        except ValueError:
            query = query.eq("booking_reference", reference)
        else:
            query = query.eq("id", booking_id)
        result = (
            query
            .eq("user_id", user["id"])
            .maybe_single()
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to load the booking.") from error
    if not result.data:
        raise HTTPException(status_code=404, detail="Booking not found.")
    return {"success": True, "data": result.data}
