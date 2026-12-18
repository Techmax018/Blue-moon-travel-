from contextlib import asynccontextmanager

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    @asynccontextmanager
    async def no_database_lifespan(application):
        application.state.database = None
        application.state.database_ready = False
        yield

    monkeypatch.setattr(app.router, "lifespan_context", no_database_lifespan)
    with TestClient(app) as test_client:
        yield test_client
