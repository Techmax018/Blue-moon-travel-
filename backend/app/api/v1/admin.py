from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from httpx import HTTPError
from postgrest.exceptions import APIError

from app.core.database import get_supabase
from app.core.security import require_roles
from app.schemas import (
    ContactStatusUpdate,
    DestinationInput,
    DestinationPatch,
    PackageInput,
    PackagePatch,
)

router = APIRouter()


def _database_error(error: APIError):
    raise HTTPException(
        status_code=400,
        detail="The change could not be saved. Check the supplied fields and database constraints.",
    ) from error


def _create(table: str, payload: dict[str, Any]):
    try:
        result = get_supabase().table(table).insert(payload).execute()
    except (APIError, HTTPError) as error:
        _database_error(error)
    if not result.data:
        raise HTTPException(status_code=503, detail="The database returned no saved record.")
    return result.data[0]


def _update(table: str, item_id: UUID, payload: dict[str, Any]):
    if not payload:
        raise HTTPException(status_code=400, detail="At least one field must be provided.")
    payload["updated_at"] = datetime.now(UTC).isoformat()
    try:
        result = get_supabase().table(table).update(payload).eq("id", str(item_id)).is_("deleted_at", "null").execute()
    except (APIError, HTTPError) as error:
        _database_error(error)
    if not result.data:
        raise HTTPException(status_code=404, detail="Record not found.")
    return result.data[0]


@router.get("/overview")
def overview(user=Depends(require_roles("super_admin", "admin", "staff"))):
    client = get_supabase()
    totals = {}
    for table in ("destinations", "packages", "bookings", "contact_messages"):
        try:
            result = client.table(table).select("id", count="exact", head=True).execute()
        except (APIError, HTTPError) as error:
            raise HTTPException(status_code=503, detail="Unable to load the admin overview.") from error
        totals[table] = result.count or 0
    return {"success": True, "data": totals}


@router.post("/destinations", status_code=status.HTTP_201_CREATED)
def create_destination(
    payload: DestinationInput,
    user=Depends(require_roles("super_admin", "admin")),
):
    record = _create("destinations", payload.model_dump(mode="json"))
    return {"success": True, "data": record}


@router.patch("/destinations/{item_id}")
def update_destination(
    item_id: UUID,
    payload: DestinationPatch,
    user=Depends(require_roles("super_admin", "admin")),
):
    record = _update("destinations", item_id, payload.model_dump(mode="json", exclude_unset=True))
    return {"success": True, "data": record}


@router.delete("/destinations/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_destination(
    item_id: UUID,
    user=Depends(require_roles("super_admin", "admin")),
):
    _update("destinations", item_id, {"is_published": False, "deleted_at": datetime.now(UTC).isoformat()})


@router.post("/packages", status_code=status.HTTP_201_CREATED)
def create_package(
    payload: PackageInput,
    user=Depends(require_roles("super_admin", "admin")),
):
    record = _create("packages", payload.model_dump(mode="json"))
    return {"success": True, "data": record}


@router.patch("/packages/{item_id}")
def update_package(
    item_id: UUID,
    payload: PackagePatch,
    user=Depends(require_roles("super_admin", "admin")),
):
    record = _update("packages", item_id, payload.model_dump(mode="json", exclude_unset=True))
    return {"success": True, "data": record}


@router.delete("/packages/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_package(
    item_id: UUID,
    user=Depends(require_roles("super_admin", "admin")),
):
    _update("packages", item_id, {"is_published": False, "is_available": False, "deleted_at": datetime.now(UTC).isoformat()})


@router.get("/contact-messages")
def list_contact_messages(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    user=Depends(require_roles("super_admin", "admin", "staff")),
):
    start = (page - 1) * page_size
    try:
        result = (
            get_supabase()
            .table("contact_messages")
            .select("*", count="exact")
            .order("created_at", desc=True)
            .range(start, start + page_size - 1)
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to load enquiries.") from error
    return {"success": True, "count": result.count or 0, "data": result.data or []}


@router.patch("/contact-messages/{item_id}")
def update_contact_message(
    item_id: UUID,
    payload: ContactStatusUpdate,
    user=Depends(require_roles("super_admin", "admin", "staff")),
):
    try:
        result = (
            get_supabase()
            .table("contact_messages")
            .update({"status": payload.status})
            .eq("id", str(item_id))
            .execute()
        )
    except (APIError, HTTPError) as error:
        _database_error(error)
    if not result.data:
        raise HTTPException(status_code=404, detail="Enquiry not found.")
    return {"success": True, "data": result.data[0]}
