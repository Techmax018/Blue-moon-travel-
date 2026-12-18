from typing import Any

from fastapi import APIRouter, Query

from app.modules.catalog.service import get_destination, list_destinations


router = APIRouter(prefix="/destinations", tags=["destinations"])


@router.get("")
async def destinations(
    category: str | None = Query(default=None, max_length=40),
    scope: str | None = Query(default=None, max_length=40),
    q: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=50),
) -> dict[str, Any]:
    items = list_destinations(category, scope, q, limit)
    return {"success": True, "count": len(items), "data": items}


@router.get("/{destination_id}")
async def destination(destination_id: str) -> dict[str, Any]:
    return {"success": True, "data": get_destination(destination_id)}
