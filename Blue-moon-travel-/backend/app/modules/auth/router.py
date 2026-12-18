from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.core.config import Settings
from app.core.dependencies import CurrentUserDep, DatabaseDep, SettingsDep
from app.modules.auth import service
from app.modules.auth.schemas import LoginRequest, RegisterRequest


router = APIRouter(prefix="/auth", tags=["authentication"])


def _require_trusted_origin(request: Request, settings: Settings) -> None:
    origin = request.headers.get("origin")
    if origin and origin.rstrip("/") not in settings.cors_origin_list:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Request origin is not allowed.",
        )


def _set_refresh_cookie(
    response: Response,
    settings: Settings,
    token: str,
) -> None:
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=token,
        max_age=settings.refresh_token_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.secure_cookies,
        samesite=settings.cookie_samesite,
        path="/api",
    )
    response.headers["Cache-Control"] = "no-store"


def _auth_response(session: dict[str, Any]) -> dict[str, Any]:
    return {
        "success": True,
        "data": {
            "accessToken": session["accessToken"],
            "expiresIn": session["expiresIn"],
            "user": session["user"],
        },
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    database: DatabaseDep,
    settings: SettingsDep,
) -> dict[str, Any]:
    _require_trusted_origin(request, settings)
    session = await service.register(database, payload, settings)
    _set_refresh_cookie(response, settings, session["refreshToken"])
    return _auth_response(session)


@router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    database: DatabaseDep,
    settings: SettingsDep,
) -> dict[str, Any]:
    _require_trusted_origin(request, settings)
    session = await service.login(database, payload, settings)
    _set_refresh_cookie(response, settings, session["refreshToken"])
    return _auth_response(session)


@router.post("/refresh")
async def refresh(
    request: Request,
    response: Response,
    database: DatabaseDep,
    settings: SettingsDep,
) -> dict[str, Any]:
    _require_trusted_origin(request, settings)
    token = request.cookies.get(settings.refresh_cookie_name)
    session = await service.rotate_refresh_token(database, token or "", settings)
    _set_refresh_cookie(response, settings, session["refreshToken"])
    return _auth_response(session)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    database: DatabaseDep,
    settings: SettingsDep,
) -> Response:
    _require_trusted_origin(request, settings)
    await service.revoke_refresh_token(
        database,
        request.cookies.get(settings.refresh_cookie_name),
    )
    response.delete_cookie(
        key=settings.refresh_cookie_name,
        path="/api",
        httponly=True,
        secure=settings.secure_cookies,
        samesite=settings.cookie_samesite,
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@router.get("/me")
async def me(user: CurrentUserDep) -> dict[str, Any]:
    return {"success": True, "data": {"user": service.public_user(user)}}
