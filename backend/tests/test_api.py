from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.v1 import bookings, catalog, contact
from app.core import database
from app.core.security import get_current_user
from app.main import app


class FakeQuery:
    def __init__(self, table_name):
        self.table_name = table_name
        self.selected = None
        self.inserted = None

    def select(self, fields, **kwargs):
        self.selected = fields
        return self

    def eq(self, *args):
        return self

    def is_(self, *args):
        return self

    def ilike(self, *args):
        return self

    def order(self, *args, **kwargs):
        return self

    def range(self, *args):
        return self

    def limit(self, *args):
        return self

    def insert(self, payload):
        self.inserted = payload
        return self

    def execute(self):
        if self.table_name == "contact_messages":
            return SimpleNamespace(data=[{"id": "message-id"}], count=1)
        if self.table_name == "destinations":
            return SimpleNamespace(data=[{"id": "destination-id", "name": "Maasai Mara"}], count=1)
        return SimpleNamespace(
            data=[{"id": "package-id", "name": "Mara Safari", "destination": {"name": "Maasai Mara"}}],
            count=1,
        )


class FakeSupabase:
    def __init__(self):
        self.queries = []

    def table(self, table_name):
        query = FakeQuery(table_name)
        self.queries.append(query)
        return query


client = TestClient(app)


def test_public_packages_include_destination_context(monkeypatch):
    fake = FakeSupabase()
    monkeypatch.setattr(catalog, "get_supabase", lambda: fake)

    response = client.get("/api/v1/packages")

    assert response.status_code == 200
    assert response.json()["data"][0]["destination"]["name"] == "Maasai Mara"
    assert "destination:destinations" in fake.queries[0].selected


def test_contact_enquiry_is_saved_without_creating_a_booking(monkeypatch):
    fake = FakeSupabase()
    monkeypatch.setattr(contact, "get_supabase", lambda: fake)

    response = client.post(
        "/api/v1/contact",
        json={
            "name": "A Traveller",
            "email": "traveller@example.com",
            "message": "Please send current safari options.",
        },
    )

    assert response.status_code == 201
    assert response.json()["data"]["id"] == "message-id"
    assert fake.queries[0].inserted["email"] == "traveller@example.com"


def test_booking_amount_cannot_be_supplied_by_the_client():
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "c0a80101-0000-4000-8000-000000000002",
        "email": "traveller@example.com",
        "role": "customer",
    }
    try:
        response = client.post(
            "/api/v1/bookings",
            json={
                "package_id": "c0a80101-0000-4000-8000-000000000001",
                "start_date": "2099-01-01",
                "end_date": "2099-01-03",
                "travelers": [{"full_name": "A Traveller"}],
                "total_price": 1,
            },
            headers={"Idempotency-Key": "test-key"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 422


def test_sample_packages_cannot_be_booked(monkeypatch):
    class SamplePackageQuery:
        def select(self, fields):
            return self

        def eq(self, *args):
            return self

        def maybe_single(self):
            return self

        def execute(self):
            return SimpleNamespace(data={"is_sample": True})

    class SamplePackageSupabase:
        def __init__(self):
            self.booking_rpc_called = False

        def table(self, table_name):
            assert table_name == "packages"
            return SamplePackageQuery()

        def rpc(self, *args, **kwargs):
            self.booking_rpc_called = True
            raise AssertionError("Sample package booking must stop before the RPC.")

    fake = SamplePackageSupabase()
    monkeypatch.setattr(bookings, "get_supabase", lambda: fake)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "c0a80101-0000-4000-8000-000000000002",
        "email": "traveller@example.com",
        "role": "customer",
    }
    try:
        response = client.post(
            "/api/v1/bookings",
            json={
                "package_id": "c0a80101-0000-4000-8000-000000000001",
                "start_date": "2099-01-01",
                "end_date": "2099-01-03",
                "travelers": [{"full_name": "A Traveller"}],
            },
            headers={"Idempotency-Key": "sample-package-test"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 409
    assert "Sample packages cannot be booked" in response.json()["detail"]
    assert not fake.booking_rpc_called


def test_booking_detail_accepts_the_booking_uuid_used_by_checkout(monkeypatch):
    class BookingLookup:
        def __init__(self):
            self.filters = []

        def select(self, fields):
            return self

        def eq(self, field, value):
            self.filters.append((field, value))
            return self

        def maybe_single(self):
            return self

        def execute(self):
            return SimpleNamespace(data={"id": booking_id, "booking_reference": "BM-TEST"})

    class BookingLookupSupabase:
        def __init__(self):
            self.query = BookingLookup()

        def table(self, table_name):
            assert table_name == "bookings"
            return self.query

    booking_id = "c0a80101-0000-4000-8000-000000000001"
    fake = BookingLookupSupabase()
    monkeypatch.setattr(bookings, "get_supabase", lambda: fake)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "c0a80101-0000-4000-8000-000000000002",
        "email": "traveller@example.com",
        "role": "customer",
    }
    try:
        response = client.get(f"/api/v1/bookings/{booking_id}")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert ("id", booking_id) in fake.query.filters


def test_booking_and_admin_data_require_authentication():
    assert client.get("/api/v1/bookings/me").status_code == 401
    assert client.get("/api/v1/admin/overview").status_code == 401


def test_production_vercel_origin_passes_cors_preflight():
    response = client.options(
        "/api/v1/packages",
        headers={
            "Origin": "https://blue-moon-travel.vercel.app",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://blue-moon-travel.vercel.app"


def test_auth_client_prefers_server_key_when_publishable_key_is_invalid(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        database,
        "settings",
        SimpleNamespace(
            supabase_url="https://example.supabase.co",
            supabase_secret_key="server-only-key",
            supabase_anon_key="invalid-publishable-key",
        ),
    )
    monkeypatch.setattr(
        database,
        "create_client",
        lambda url, key: captured.update(url=url, key=key) or object(),
    )

    database.get_auth_client()

    assert captured == {
        "url": "https://example.supabase.co",
        "key": "server-only-key",
    }
