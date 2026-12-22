from fastapi import APIRouter, HTTPException, Query
from httpx import HTTPError
from postgrest.exceptions import APIError

from app.core.database import get_supabase

destinations_router = APIRouter()
packages_router = APIRouter()
gallery_router = APIRouter()
testimonials_router = APIRouter()


def _public_list(
    table: str,
    page: int,
    page_size: int,
    search: str | None = None,
    destination_id: str | None = None,
):
    start = (page - 1) * page_size
    selection = "*, destination:destinations(name, country, city, category)" if table == "packages" else "*"
    query = (
        get_supabase()
        .table(table)
        .select(selection, count="exact")
        .eq("is_published", True)
        .is_("deleted_at", "null")
    )
    if table == "packages":
        query = query.eq("is_available", True)
    if search:
        query = query.ilike("name", f"%{search.strip()}%")
    if destination_id:
        query = query.eq("destination_id", destination_id)
    try:
        result = query.order("created_at", desc=True).range(start, start + page_size - 1).execute()
    except (APIError, HTTPError) as error:
        raise HTTPException(
            status_code=503,
            detail=f"The {table} catalogue is unavailable. Check that the Supabase migration has been applied.",
        ) from error
    return {"success": True, "count": result.count or 0, "data": result.data or []}


def _public_detail(table: str, identifier: str):
    query = get_supabase().table(table).select("*").eq("is_published", True).is_("deleted_at", "null")
    if table == "packages":
        query = query.eq("is_available", True)
    if len(identifier) == 36 and identifier.count("-") == 4:
        query = query.eq("id", identifier)
    else:
        query = query.eq("slug", identifier)
    try:
        result = query.maybe_single().execute()
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail=f"The {table} catalogue is unavailable.") from error
    if not result.data:
        raise HTTPException(status_code=404, detail=f"{table[:-1].capitalize()} not found.")
    return {"success": True, "data": result.data}


@destinations_router.get("")
def list_destinations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=100),
    search: str | None = Query(default=None, max_length=100),
):
    return _public_list("destinations", page, page_size, search)


@destinations_router.get("/{identifier}")
def get_destination(identifier: str):
    return _public_detail("destinations", identifier)


@packages_router.get("")
def list_packages(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=100),
    search: str | None = Query(default=None, max_length=100),
    destination_id: str | None = Query(default=None, max_length=36),
):
    return _public_list("packages", page, page_size, search, destination_id)


@packages_router.get("/{identifier}")
def get_package(identifier: str):
    return _public_detail("packages", identifier)


@gallery_router.get("")
def list_gallery(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=100),
):
    return _public_list("gallery", page, page_size)


@testimonials_router.get("")
def list_testimonials(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
):
    return _public_list("testimonials", page, page_size)
