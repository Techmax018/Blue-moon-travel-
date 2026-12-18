from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.modules.bookings.schemas import BookingCreate
from app.modules.bookings.service import create_booking
from app.modules.catalog.service import list_destinations
from tests.fakes import FakeDatabase


def booking_payload(destination_id, **overrides):
    return BookingCreate.model_validate({
        "destinationId": destination_id,
        "startDate": date.today() + timedelta(days=1),
        "endDate": date.today() + timedelta(days=5),
        "numberOfTravelers": 2,
        "idempotencyKey": "test-key-with-enough-length",
        **overrides,
    })


@pytest.mark.asyncio
async def test_booking_prices_are_calculated_from_catalog_and_replayed_idempotently():
    database = FakeDatabase()
    user = {"id": str(uuid4())}
    destination = list_destinations(limit=1)[0]
    request = booking_payload(destination["id"])

    booking, created = await create_booking(database, user, request)
    replay, replay_created = await create_booking(database, user, request)

    expected_amount = int(Decimal(str(destination["price"])) * 100 * 2)
    assert created
    assert not replay_created
    assert booking["total_amount_minor"] == expected_amount
    assert replay["id"] == booking["id"]
    assert len(database.collections["bookings"].rows) == 1


@pytest.mark.asyncio
async def test_reusing_an_idempotency_key_for_a_different_booking_is_rejected():
    database = FakeDatabase()
    user = {"id": str(uuid4())}
    destination = list_destinations(limit=2)
    first = booking_payload(destination[0]["id"])
    different = booking_payload(
        destination[1]["id"],
        idempotencyKey=first.idempotency_key,
    )

    await create_booking(database, user, first)
    with pytest.raises(HTTPException) as error:
        await create_booking(database, user, different)

    assert error.value.status_code == 409


def test_booking_request_rejects_client_supplied_price():
    destination = list_destinations(limit=1)[0]

    with pytest.raises(ValidationError):
        booking_payload(destination["id"], totalPrice=1)
