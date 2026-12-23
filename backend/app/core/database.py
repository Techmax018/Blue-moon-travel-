from functools import lru_cache

from fastapi import HTTPException
from supabase import Client, create_client

from app.core.config import settings


def require_supabase_config() -> tuple[str, str]:
    if not settings.supabase_url or not settings.supabase_secret_key:
        raise HTTPException(
            status_code=503,
            detail="Supabase is not configured on the backend.",
        )
    return settings.supabase_url, settings.supabase_secret_key


@lru_cache(maxsize=1)
def get_supabase() -> Client:
    url, secret_key = require_supabase_config()
    return create_client(url, secret_key)


def get_auth_client() -> Client:
    api_key = settings.supabase_secret_key or settings.supabase_anon_key
    if not settings.supabase_url or not api_key:
        raise HTTPException(status_code=503, detail="Supabase Auth is not configured on the backend.")
    return create_client(settings.supabase_url, api_key)
