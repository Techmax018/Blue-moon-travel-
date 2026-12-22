import logging

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from httpx import HTTPError
from postgrest.exceptions import APIError

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import get_supabase

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="BlueMoon Travels API",
    version="1.0.0",
    description="Travel catalogue, customer enquiries, and booking API.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)
app.include_router(api_router, prefix="/api/v1")


@app.get("/api/health", tags=["health"])
@app.get("/health", tags=["health"], include_in_schema=False)
def health():
    try:
        get_supabase().table("destinations").select("id").limit(1).execute()
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Supabase health check failed.") from error
    return {"status": "ok", "service": "bluemoon-travels-api", "database": "connected"}
