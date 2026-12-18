import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

import httpx
from fastapi import FastAPI, HTTPException, Request, status
from postgrest.exceptions import APIError
from supabase import AsyncClient, SupabaseException, create_async_client

from app.core.config import Settings


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    client: AsyncClient | None = None
    app.state.database_ready = False

    if settings.supabase_url and settings.supabase_service_role_key.get_secret_value():
        try:
            client = await create_async_client(
                settings.supabase_url,
                settings.supabase_service_role_key.get_secret_value(),
            )
            response = await client.rpc("api_health_check").execute()
            app.state.database_ready = response.data is True
            if app.state.database_ready:
                logger.info("Supabase connection is ready.")
            else:
                logger.error("Supabase health check returned an unexpected response.")
        except (APIError, httpx.HTTPError, SupabaseException, ValueError) as error:
            logger.error(
                "Supabase initialization failed (%s); data endpoints remain unavailable.",
                type(error).__name__,
            )
    else:
        logger.warning(
            "Supabase credentials are not configured; data endpoints remain unavailable."
        )

    app.state.database = client

    try:
        yield
    finally:
        if client is not None:
            await client.postgrest.aclose()
            await client.auth.close()
            await client.realtime.close()


async def get_database(request: Request):
    if not getattr(request.app.state, "database_ready", False):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase is unavailable or not configured.",
        )
    return request.app.state.database


async def check_database(request: Request) -> bool:
    client: AsyncClient | None = getattr(request.app.state, "database", None)
    if client is None:
        return False
    try:
        response = await client.rpc("api_health_check").execute()
        ready = response.data is True
        request.app.state.database_ready = ready
        return ready
    except (APIError, httpx.HTTPError):
        request.app.state.database_ready = False
        return False
