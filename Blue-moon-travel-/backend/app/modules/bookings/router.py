from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import (
    CurrentUserDep,
    DatabaseDep,
    require_admin,
)
from app.modules.bookings import service
from app.modules.bookings.schemas import BookingCreate


router = APIRouter(prefix="/bookings", tags=["bookings"])
compat_router = APIRouter(prefix="/api/bookings", tags=["legacy compatibility"])


@router.post("", status_code=status.HTTP_201_CREATED)
@compat_router.post("")
async def create_booking(
    payload: BookingCreate,
    database: DatabaseDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    booking, created = await service.create_booking(database, user, payload)
    return {
        "success": True,
        "data": service.serialize_booking(booking),
        "idempotentReplay": not created,
    }


@router.get("")
async def my_bookings(
    database: DatabaseDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    items = await service.get_user_bookings(database, user["id"])
    return {"success": True, "count": len(items), "data": items}


@router.get("/{booking_id}")
@compat_router.get("/{booking_id}")
async def my_booking(
    booking_id: str,
    database: DatabaseDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    return {
        "success": True,
        "data": await service.get_user_booking(database, user["id"], booking_id),
    }


@router.post("/{booking_id}/cancel")
@compat_router.put("/{booking_id}/cancel")
async def cancel_booking(
    booking_id: str,
    database: DatabaseDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    return {
        "success": True,
        "data": await service.cancel_user_booking(
            database,
            user["id"],
            booking_id,
        ),
    }


@compat_router.get("")
async def admin_bookings(
    database: DatabaseDep,
    _: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    response = await (
        database.table("bookings")
        .select("*")
        .order("created_at", desc=True)
        .limit(100)
        .execute()
    )
    items = [service.serialize_booking(item) for item in response.data]
    return {"success": True, "count": len(items), "data": items}


@compat_router.get("/user/{user_id}")
async def bookings_for_user(
    user_id: str,
    database: DatabaseDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    try:
        requested_user_id = str(UUID(user_id))
    except ValueError:
        requested_user_id = ""
    if requested_user_id != user["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You may only view your own bookings.",
        )
    items = await service.get_user_bookings(database, user["id"])
    return {"success": True, "count": len(items), "data": items}
