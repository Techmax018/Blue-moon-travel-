import json
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status

from app.core.config import PROJECT_ROOT


_catalog_path = PROJECT_ROOT / "data" / "destinations.json"
with _catalog_path.open(encoding="utf-8") as catalog_file:
    _destinations: list[dict[str, Any]] = json.load(catalog_file)

_destinations_by_id = {destination["id"]: destination for destination in _destinations}


def list_destinations(
    category: str | None = None,
    scope: str | None = None,
    query: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    normalized_query = query.strip().casefold() if query else ""
    normalized_category = category.strip().casefold().replace(" ", "-") if category else ""
    results = []
    for destination in _destinations:
        if (
            normalized_category
            and normalized_category != "all"
            and normalized_category
            not in {item.casefold() for item in destination["categories"]}
        ):
            continue
        if scope and scope.casefold() != destination["scope"].casefold():
            continue
        searchable = " ".join(
            [
                destination["title"],
                destination["location"],
                destination["description"],
                *destination.get("tags", []),
            ]
        ).casefold()
        if normalized_query and normalized_query not in searchable:
            continue
        results.append(destination)
        if len(results) >= limit:
            break
    return results


def get_destination(destination_id: str) -> dict[str, Any]:
    destination = _destinations_by_id.get(destination_id)
    if destination is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination not found.",
        )
    return destination
