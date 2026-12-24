from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api.v1 import payments
from app.core import payhero
from app.core.payhero import PayHeroRejectedError, PayHeroRequestError
from app.schemas import PaymentInitiateRequest


class FakeQuery:
    def __init__(self, table_name, booking_reference="BM-TEST"):
        self.table_name = table_name
        self.booking_reference = booking_reference
        self.selected = None
        self.updated = None

    def select(self, fields):
        self.selected = fields
        return self

    def update(self, values):
        self.updated = values
        return self

    def eq(self, *args):
        return self

    def in_(self, *args):
        return self

    def maybe_single(self):
        return self

    def execute(self):
        if self.table_name == "bookings":
            return SimpleNamespace(data={"booking_reference": self.booking_reference})
        return SimpleNamespace(data=[self.updated] if self.updated else [])


class FakeSupabase:
    def __init__(self, rpc_data):
        self.rpc_data = rpc_data
        self.rpc_calls = []
        self.table_queries = []

    def rpc(self, function_name, parameters):
        self.rpc_calls.append((function_name, parameters))
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=self.rpc_data))

    def table(self, table_name):
        query = FakeQuery(table_name)
        self.table_queries.append(query)
        return query


def test_initiation_uses_server_calculated_booking_total(monkeypatch):
    payment = {
        "id": "78a67d2e-552e-44eb-ae5d-78de37721d4f",
        "booking_id": "17111b8a-3ac5-4e50-a9e7-88132e82bde4",
        "external_reference": "BM-PY-TEST",
        "amount": "145000.00",
        "currency": "KES",
        "provider_reference": None,
    }
    fake = FakeSupabase({"result": "created", "payment": payment})
    captured = {}
    monkeypatch.setattr(payments, "get_supabase", lambda: fake)
    monkeypatch.setattr(payments, "validate_payhero_configuration", lambda: (8123, "https://api.test/callback", "https://site.test/payment"))
    monkeypatch.setattr(
        payments,
        "initiate_stk_push",
        lambda **kwargs: captured.update(kwargs) or {"success": True, "reference": "PH-REF-1"},
    )

    result = payments.initiate_payment(
        PaymentInitiateRequest(
            booking_id=payment["booking_id"],
            phone_number="0712345678",
        ),
        user={"id": "8f82464c-5934-471e-89a7-c5222e986e71"},
        idempotency_key="attempt-1",
    )

    assert captured["amount"] == 145000
    assert captured["phone_number"] == "254712345678"
    assert captured["external_reference"] == "BM-PY-TEST"
    assert fake.rpc_calls[0][0] == "start_payhero_payment"
    assert result["data"]["provider_reference"] == "PH-REF-1"
    assert result["data"]["booking_reference"] == "BM-TEST"


def test_payment_request_rejects_client_supplied_amount():
    with pytest.raises(ValidationError):
        PaymentInitiateRequest.model_validate({
            "booking_id": "17111b8a-3ac5-4e50-a9e7-88132e82bde4",
            "phone_number": "0712345678",
            "amount": 1,
        })


def test_payhero_stk_request_uses_configured_channel_and_server_callback(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        payhero,
        "settings",
        SimpleNamespace(payhero_basic_auth_token="test-basic-token"),
    )
    monkeypatch.setattr(
        payhero.httpx,
        "post",
        lambda url, **kwargs: captured.update(url=url, **kwargs) or SimpleNamespace(
            status_code=201,
            json=lambda: {"success": True, "data": {"reference": "PH-REF-1"}},
        ),
    )

    result = payhero.initiate_stk_push(
        amount=145000,
        phone_number="254712345678",
        channel_id=8123,
        external_reference="BM-PY-TEST",
        callback_url="https://api.test/api/v1/payments/callback",
    )

    assert captured["headers"]["Authorization"] == "Basic test-basic-token"
    assert captured["json"]["amount"] == 145000
    assert captured["json"]["channel_id"] == 8123
    assert captured["json"]["callback_url"] == "https://api.test/api/v1/payments/callback"
    assert result == {"reference": "PH-REF-1", "success": True}


def test_payhero_client_reports_definitive_provider_rejection(monkeypatch):
    monkeypatch.setattr(
        payhero,
        "settings",
        SimpleNamespace(payhero_basic_auth_token="test-basic-token"),
    )
    monkeypatch.setattr(
        payhero.httpx,
        "post",
        lambda *args, **kwargs: SimpleNamespace(status_code=400),
    )

    with pytest.raises(PayHeroRejectedError):
        payhero.initiate_stk_push(
            amount=145000,
            phone_number="254712345678",
            channel_id=8123,
            external_reference="BM-PY-TEST",
            callback_url="https://api.test/api/v1/payments/callback",
        )


def test_payhero_conflict_is_treated_as_unconfirmed_not_rejected(monkeypatch):
    monkeypatch.setattr(
        payhero,
        "settings",
        SimpleNamespace(payhero_basic_auth_token="test-basic-token"),
    )
    monkeypatch.setattr(
        payhero.httpx,
        "post",
        lambda *args, **kwargs: SimpleNamespace(status_code=409),
    )

    with pytest.raises(PayHeroRequestError):
        payhero.initiate_stk_push(
            amount=145000,
            phone_number="254712345678",
            channel_id=8123,
            external_reference="BM-PY-TEST",
            callback_url="https://api.test/api/v1/payments/callback",
        )


def test_status_reconciliation_rejects_mismatched_external_reference(monkeypatch):
    fake = FakeSupabase(None)
    monkeypatch.setattr(payments, "get_supabase", lambda: fake)
    monkeypatch.setattr(
        payments,
        "get_transaction_status",
        lambda reference: {
            "status": "SUCCESS",
            "reference": reference,
            "external_reference": "another-booking",
            "provider": "m-pesa",
            "amount": "145000",
            "currency": "KES",
        },
    )

    with pytest.raises(HTTPException) as error:
        payments._reconcile_payment({
            "provider_reference": "PH-REF-1",
            "external_reference": "BM-PY-TEST",
            "amount": "145000",
            "currency": "KES",
        })

    assert error.value.status_code == 409
    assert not fake.rpc_calls


def test_verified_provider_status_is_settled_with_the_database_rpc(monkeypatch):
    fake = FakeSupabase({"result": "settled", "payment": {"status": "successful"}})
    monkeypatch.setattr(payments, "get_supabase", lambda: fake)
    monkeypatch.setattr(
        payments,
        "get_transaction_status",
        lambda reference: {
            "status": "SUCCESS",
            "reference": reference,
            "external_reference": "BM-PY-TEST",
            "provider": "m-pesa",
            "amount": "145000",
            "currency": "KES",
        },
    )

    result = payments._reconcile_payment({
        "provider_reference": "PH-REF-1",
        "external_reference": "BM-PY-TEST",
        "amount": "145000",
        "currency": "KES",
    })

    assert result["status"] == "successful"
    assert fake.rpc_calls[0][0] == "settle_verified_payhero_payment"
    assert fake.rpc_calls[0][1]["p_amount"] == "145000"
