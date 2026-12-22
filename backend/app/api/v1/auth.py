from fastapi import APIRouter, Depends, HTTPException
from httpx import HTTPError
from supabase_auth.errors import AuthError

from app.core.database import get_auth_client
from app.core.security import get_current_user
from app.schemas import LoginRequest, RegisterRequest

router = APIRouter()


def _session_response(response):
    user = getattr(response, "user", None)
    session = getattr(response, "session", None)
    return {
        "success": True,
        "data": {
            "user": {"id": str(user.id), "email": user.email} if user else None,
            "access_token": session.access_token if session else None,
            "refresh_token": session.refresh_token if session else None,
            "expires_at": session.expires_at if session else None,
        },
        "message": None if session else "Check your email to verify your account.",
    }


@router.post("/register", status_code=201)
def register(payload: RegisterRequest):
    try:
        response = get_auth_client().auth.sign_up({
            "email": payload.email,
            "password": payload.password,
            "options": {"data": {"full_name": payload.full_name}},
        })
    except AuthError as error:
        raise HTTPException(status_code=400, detail="Unable to register with those details.") from error
    except HTTPError as error:
        raise HTTPException(status_code=503, detail="Supabase Auth is temporarily unavailable.") from error
    return _session_response(response)


@router.post("/login")
def login(payload: LoginRequest):
    try:
        response = get_auth_client().auth.sign_in_with_password({
            "email": payload.email,
            "password": payload.password,
        })
    except AuthError as error:
        raise HTTPException(status_code=401, detail="Email or password is incorrect.") from error
    except HTTPError as error:
        raise HTTPException(status_code=503, detail="Supabase Auth is temporarily unavailable.") from error
    return _session_response(response)


@router.get("/me")
def me(user=Depends(get_current_user)):
    return {"success": True, "data": user}
