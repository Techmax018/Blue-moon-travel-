import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from app.core.config import Settings
from app.modules.auth.schemas import LoginRequest, RegisterRequest
from app.modules.auth.service import login, register
from tests.fakes import FakeDatabase


def auth_settings():
    return Settings(
        _env_file=None,
        jwt_secret=SecretStr("test-secret-that-is-long-enough-to-sign-tokens"),
    )


@pytest.mark.asyncio
async def test_register_creates_a_hashed_account_and_login_returns_a_session():
    database = FakeDatabase()
    settings = auth_settings()
    registration = RegisterRequest(
        name="  Traveller  ",
        email="TRAVELLER@example.com",
        password="a-very-secure-password",
    )

    registered = await register(database, registration, settings)
    logged_in = await login(
        database,
        LoginRequest(email="traveller@example.com", password="a-very-secure-password"),
        settings,
    )

    assert registered["user"]["name"] == "Traveller"
    assert registered["user"]["email"] == "traveller@example.com"
    assert registered["accessToken"]
    assert registered["refreshToken"]
    assert database.collections["users"].rows[0]["password_hash"].startswith("$argon2id$")
    assert logged_in["user"]["id"] == registered["user"]["id"]
    assert len(database.collections["sessions"].rows) == 2


@pytest.mark.asyncio
async def test_registration_rejects_duplicate_email_and_login_rejects_wrong_password():
    database = FakeDatabase()
    settings = auth_settings()
    registration = RegisterRequest(
        name="Traveller",
        email="traveller@example.com",
        password="a-very-secure-password",
    )
    await register(database, registration, settings)

    with pytest.raises(HTTPException) as duplicate_error:
        await register(database, registration, settings)
    with pytest.raises(HTTPException) as login_error:
        await login(
            database,
            LoginRequest(email="traveller@example.com", password="incorrect-password"),
            settings,
        )

    assert duplicate_error.value.status_code == 409
    assert login_error.value.status_code == 401
