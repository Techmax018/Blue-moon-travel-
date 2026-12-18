from datetime import date, timedelta
from uuid import uuid4

from app.core.database import get_database
from app.core.dependencies import get_current_user
from app.main import app
from app.modules.catalog.service import list_destinations
from tests.fakes import FakeDatabase


def test_health_and_destination_catalog_routes_are_registered(client):
    health = client.get("/api/v1/health")
    destinations = client.get("/api/v1/destinations")
    schema = client.get("/openapi.json")

    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert destinations.status_code == 200
    assert destinations.json()["count"] == 24
    assert schema.status_code == 200
    assert "/api/v1/auth/register" in schema.json()["paths"]
    assert "/api/v1/bookings" in schema.json()["paths"]
    assert "/api/v1/payments/initialize" in schema.json()["paths"]


def test_catalog_filters_by_category_and_scope(client):
    response = client.get(
        "/api/v1/destinations",
        params={"category": "Safaris", "scope": "Kenya"},
    )

    assert response.status_code == 200
    items = response.json()["data"]
    assert items
    assert all(
        "safaris" in {category.casefold() for category in item["categories"]}
        for item in items
    )
    assert all(item["scope"] == "Kenya" for item in items)


def test_database_dependent_routes_report_unavailable(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Blue Moon",
            "email": "traveller@example.com",
            "password": "a-very-secure-password",
        },
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Supabase is unavailable or not configured."


def test_authenticated_booking_api_creates_lists_and_replays_idempotently(client):
    database = FakeDatabase()
    user = {"id": str(uuid4()), "name": "Traveller", "email": "traveller@example.com"}
    destination = list_destinations(limit=1)[0]
    request = {
        "destinationId": destination["id"],
        "startDate": (date.today() + timedelta(days=1)).isoformat(),
        "endDate": (date.today() + timedelta(days=5)).isoformat(),
        "numberOfTravelers": 2,
        "idempotencyKey": "booking-api-test-key",
    }
    app.dependency_overrides[get_database] = lambda: database
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        created = client.post("/api/v1/bookings", json=request)
        replay = client.post("/api/v1/bookings", json=request)
        listed = client.get("/api/v1/bookings")
    finally:
        app.dependency_overrides.clear()

    assert created.status_code == 201
    assert created.json()["data"]["totalAmountMinor"] == destination["price"] * 100 * 2
    assert replay.status_code == 201
    assert replay.json()["idempotentReplay"] is True
    assert replay.json()["data"]["bookingId"] == created.json()["data"]["bookingId"]
    assert listed.status_code == 200
    assert listed.json()["count"] == 1
