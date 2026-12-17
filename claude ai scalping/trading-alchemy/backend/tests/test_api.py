import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.api import STATE, app  # noqa: E402


TOKEN = "test-token-with-more-than-32-characters"


class TestAPIAuthentication(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"TA_API_TOKEN": TOKEN})
        self.env.start()
        self.client = TestClient(app)
        STATE.update(mode="paper", kill_switch=False, live_trading_enabled=False)

    def tearDown(self):
        self.client.close()
        self.env.stop()

    def test_health_is_public(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_protected_routes_reject_missing_or_invalid_tokens(self):
        requests = [
            ("get", "/state", None),
            ("post", "/kill-switch", {"enabled": True}),
            ("post", "/analyze", {"symbol": "XAUUSD", "direction": "LONG", "htf": [], "ltf": []}),
        ]
        for method, path, body in requests:
            with self.subTest(path=path, credentials="missing"):
                kwargs = {"json": body} if body is not None else {}
                response = getattr(self.client, method)(path, **kwargs)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.headers.get("www-authenticate"), "Bearer")

            with self.subTest(path=path, credentials="invalid"):
                response = getattr(self.client, method)(
                    path,
                    headers={"Authorization": "Bearer incorrect-token"},
                    **kwargs,
                )
                self.assertEqual(response.status_code, 401)

    def test_valid_token_allows_protected_routes(self):
        headers = {"Authorization": f"Bearer {TOKEN}"}
        self.assertEqual(self.client.get("/state", headers=headers).status_code, 200)
        changed = self.client.post("/kill-switch", json={"enabled": True}, headers=headers)
        self.assertEqual(changed.status_code, 200)
        self.assertTrue(changed.json()["kill_switch"])
        analysis = self.client.post(
            "/analyze",
            json={"symbol": "XAUUSD", "direction": "LONG", "htf": [], "ltf": []},
            headers=headers,
        )
        self.assertEqual(analysis.status_code, 200)

    def test_missing_or_short_configured_token_fails_closed(self):
        for configured in ("", "too-short"):
            with self.subTest(configured=repr(configured)):
                with patch.dict(os.environ, {"TA_API_TOKEN": configured}):
                    response = self.client.get(
                        "/state",
                        headers={"Authorization": f"Bearer {TOKEN}"},
                    )
                self.assertEqual(response.status_code, 503)
