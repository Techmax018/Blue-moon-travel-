import logging
import uuid
from contextlib import asynccontextmanager
from typing import AsyncIterator

import httpx
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from postgrest.exceptions import APIError

from app.api import compat_router, versioned_router
from app.core.config import get_settings
from app.core.database import check_database, lifespan as supabase_lifespan


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("bluemoon.api")
settings = get_settings()


@asynccontextmanager
async def app_lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.settings = settings
    async with supabase_lifespan(app):
        yield


app = FastAPI(
    title="BlueMoon Travels API",
    version="1.0.0",
    lifespan=app_lifespan,
    docs_url="/api/docs" if settings.app_env != "production" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def request_security_headers(request: Request, call_next):
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if settings.app_env == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.exception_handler(APIError)
@app.exception_handler(httpx.HTTPError)
async def handle_database_error(request: Request, error: Exception):
    logger.error(
        "Supabase request failed (%s), request_id=%s",
        type(error).__name__,
        getattr(request.state, "request_id", "unavailable"),
    )
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "success": False,
            "detail": "Database is temporarily unavailable.",
            "requestId": getattr(request.state, "request_id", None),
        },
    )


app.include_router(versioned_router)
app.include_router(compat_router)


@app.get("/")
async def root() -> dict[str, str]:
    return {"name": "BlueMoon Travels API", "version": "1.0.0"}


@app.get("/healthz")
@app.get("/api/health")
@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/readyz")
@app.get("/api/ready")
@app.get("/api/v1/health/ready")
async def readiness(request: Request) -> dict[str, str]:
    if not await check_database(request):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase is not ready.",
        )
    return {"status": "ready", "database": "connected"}


