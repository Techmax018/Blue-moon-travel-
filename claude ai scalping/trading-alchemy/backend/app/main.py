"""Canonical ASGI entry point: ``uvicorn app.main:app``."""

from fastapi.responses import HTMLResponse

from .api import app
from .dashboard import DASHBOARD_HTML, router as dashboard_router
from .routers.execution import router as execution_router

app.include_router(execution_router)
app.include_router(dashboard_router)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def dashboard_home() -> HTMLResponse:
    return HTMLResponse(DASHBOARD_HTML)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


__all__ = ["app"]
