from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from postgrest.exceptions import APIError
from supabase import AsyncClient

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)
from app.modules.auth.schemas import LoginRequest, RegisterRequest


def public_user(user: dict[str, Any]) -> dict[str, str]:
    return {
        "id": str(user["id"]),
        "name": user["name"],
        "email": user["email"],
        "role": user.get("role", "customer"),
    }


def _access_token(user_id: str, settings: Settings) -> str:
    try:
        return create_access_token(user_id, settings)
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured on this server.",
        ) from error


async def _issue_session(
    database: AsyncClient,
    user: dict[str, Any],
    settings: Settings,
) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    refresh_token = new_refresh_token()
    expires_at = now + timedelta(days=settings.refresh_token_days)
    access_token = _access_token(str(user["id"]), settings)
    await (
        database.table("sessions")
        .insert(
            {
                "user_id": user["id"],
                "token_hash": hash_refresh_token(refresh_token),
                "created_at": now.isoformat(),
                "expires_at": expires_at.isoformat(),
            }
        )
        .execute()
    )
    return {
        "accessToken": access_token,
        "refreshToken": refresh_token,
        "expiresIn": settings.access_token_minutes * 60,
        "user": public_user(user),
    }


async def register(
    database: AsyncClient,
    data: RegisterRequest,
    settings: Settings,
) -> dict[str, Any]:
    email = str(data.email).strip().lower()
    now = datetime.now(timezone.utc).isoformat()
    try:
        response = await (
            database.table("users")
            .insert(
                {
                    "name": data.name,
                    "email": email,
                    "password_hash": hash_password(data.password),
                    "role": "customer",
                    "is_active": True,
                    "created_at": now,
                    "updated_at": now,
                }
            )
            .select("*")
            .single()
            .execute()
        )
    except APIError as error:
        if error.code == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            ) from error
        raise

    return await _issue_session(database, response.data, settings)


async def login(
    database: AsyncClient,
    data: LoginRequest,
    settings: Settings,
) -> dict[str, Any]:
    email = str(data.email).strip().lower()
    response = await (
        database.table("users")
        .select("*")
        .eq("email", email)
        .eq("is_active", True)
        .maybe_single()
        .execute()
    )
    user = response.data
    password_hash = user.get("password_hash") if user else None
    if not password_hash or not password_hash.startswith("$argon2id$"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect.",
        )
    try:
        valid_password = verify_password(data.password, password_hash)
    except (ValueError, TypeError):
        valid_password = False
    if not valid_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect.",
        )
    return await _issue_session(database, user, settings)


async def rotate_refresh_token(
    database: AsyncClient,
    token: str,
    settings: Settings,
) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    response = await (
        database.table("sessions")
        .update({"revoked_at": now.isoformat()})
        .eq("token_hash", hash_refresh_token(token))
        .is_("revoked_at", "null")
        .gt("expires_at", now.isoformat())
        .select("*")
        .maybe_single()
        .execute()
    )
    session = response.data
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh session is invalid or expired.",
        )

    user_response = await (
        database.table("users")
        .select("*")
        .eq("id", str(UUID(session["user_id"])))
        .eq("is_active", True)
        .maybe_single()
        .execute()
    )
    user = user_response.data
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The account is unavailable.",
        )
    return await _issue_session(database, user, settings)


async def revoke_refresh_token(database: AsyncClient, token: str | None) -> None:
    if not token:
        return
    await (
        database.table("sessions")
        .update({"revoked_at": datetime.now(timezone.utc).isoformat()})
        .eq("token_hash", hash_refresh_token(token))
        .is_("revoked_at", "null")
        .execute()
    )
