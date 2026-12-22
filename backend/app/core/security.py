from collections.abc import Callable
from typing import Any

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from httpx import HTTPError
from postgrest.exceptions import APIError
from supabase_auth.errors import AuthError

from app.core.database import get_auth_client, get_supabase

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication is required.")
    try:
        response = get_auth_client().auth.get_user(credentials.credentials)
    except AuthError as error:
        raise HTTPException(status_code=401, detail="The access token is invalid or expired.") from error
    except HTTPError as error:
        raise HTTPException(status_code=503, detail="Supabase Auth is temporarily unavailable.") from error

    user = getattr(response, "user", None)
    if user is None:
        raise HTTPException(status_code=401, detail="The access token is invalid or expired.")

    try:
        profile = (
            get_supabase()
            .table("profiles")
            .select("role")
            .eq("id", str(user.id))
            .maybe_single()
            .execute()
            .data
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to verify the customer profile.") from error
    return {
        "id": str(user.id),
        "email": user.email,
        "role": profile.get("role", "customer") if profile else "customer",
    }


def require_roles(*roles: str) -> Callable:
    def role_dependency(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        if user["role"] not in roles:
            raise HTTPException(status_code=403, detail="This account is not permitted to perform this action.")
        return user

    return role_dependency
