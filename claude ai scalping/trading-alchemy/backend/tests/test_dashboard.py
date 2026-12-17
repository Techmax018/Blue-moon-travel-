import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.dashboard import configure_dashboard_provider  # noqa: E402
from app.state import OPERATOR_STATE  # noqa: E402


TOKEN = "dashboard-test-token-with-more-than-32-chars"
BRIDGE_TOKEN = "dashboard-bridge-token-with-more-than-32-chars"


def _bridge_snapshot(**overrides):
    data = {
        "available": True,
        "source_status": "BasketGuard state connected",
        "floating_pnl_usd": -25.0,
        "entry_block": False,
        "ea_heartbeat_age_seconds": 1.0,
        "equity_usd": 10_000.0,
        "margin_usd": 100.0,
        "plan_1": {"status": "UNAVAILABLE"},
        "plan_2": {"status": "UNAVAILABLE"},
        "tranches": [],
    }
    data.update(overrides)
    return data


class TestDashboard(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(
            os.environ,
            {
                "TA_API_TOKEN": TOKEN,
                "TA_MT5_BRIDGE_TOKEN": BRIDGE_TOKEN,
                "TA_MT5_BRIDGE_MAX_AGE_SECONDS": "10",
            },
        )
        self.env.start()
        self.client = TestClient(app)
        OPERATOR_STATE.update(mode="paper", kill_switch=False, live_trading_enabled=False)
        self.headers = {"Authorization": f"Bearer {TOKEN}"}

    def tearDown(self):
        if hasattr(app.state, "ta_dashboard_provider"):
            delattr(app.state, "ta_dashboard_provider")
        for name in ("ta_mt5_bridge_snapshot", "ta_mt5_bridge_received_at"):
            if hasattr(app.state, name):
                delattr(app.state, name)
        from app import dashboard as dashboard_module

        dashboard_module._last_provider_error = None
        self.client.close()
        self.env.stop()

    def test_dashboard_returns_standalone_html(self):
        for path in ("/", "/dashboard"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertIn("text/html", response.headers["content-type"])
                self.assertIn("Trading Alchemy", response.text)
                self.assertIn("cdn.tailwindcss.com", response.text)
                self.assertIn('setInterval(poll, 2000)', response.text)
                self.assertIn('clearInterval(pollTimer)', response.text)
                self.assertIn('rel="icon"', response.text)
                self.assertIn("/kill-switch", response.text)

    def test_health_is_registered_on_canonical_app(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_state_is_authenticated_and_reports_provider_unavailable(self):
        self.assertEqual(self.client.get("/state").status_code, 401)
        response = self.client.get("/state", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["monitoring"]["available"])
        self.assertIsNone(response.json()["monitoring"]["floating_pnl_usd"])

    def test_bridge_rejects_missing_or_invalid_token(self):
        for headers in ({}, {"X-TA-Bridge-Token": "invalid"}):
            response = self.client.post(
                "/bridge/mt5/snapshot",
                json=_bridge_snapshot(),
                headers=headers,
            )
            self.assertEqual(response.status_code, 401)

    def test_bridge_requires_configured_token(self):
        with patch.dict(os.environ, {"TA_MT5_BRIDGE_TOKEN": ""}):
            response = self.client.post(
                "/bridge/mt5/snapshot",
                json=_bridge_snapshot(),
                headers={"X-TA-Bridge-Token": BRIDGE_TOKEN},
            )
        self.assertEqual(response.status_code, 503)

    def test_bridge_snapshot_updates_authenticated_dashboard_state(self):
        response = self.client.post(
            "/bridge/mt5/snapshot",
            json=_bridge_snapshot(),
            headers={"X-TA-Bridge-Token": BRIDGE_TOKEN},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), {"status": "accepted"})

        state = self.client.get("/state", headers=self.headers)
        self.assertEqual(state.status_code, 200)
        monitoring = state.json()["monitoring"]
        self.assertTrue(monitoring["available"])
        self.assertFalse(monitoring["entry_block"])
        self.assertEqual(monitoring["floating_pnl_usd"], -25.0)

    def test_bridge_keeps_missing_basket_guard_global_unknown(self):
        response = self.client.post(
            "/bridge/mt5/snapshot",
            json=_bridge_snapshot(entry_block=None),
            headers={"X-TA-Bridge-Token": BRIDGE_TOKEN},
        )
        self.assertEqual(response.status_code, 200)
        monitoring = self.client.get("/state", headers=self.headers).json()["monitoring"]
        self.assertTrue(monitoring["available"])
        self.assertIsNone(monitoring["entry_block"])

    def test_bridge_can_report_unknown_entry_block_but_keeps_it_unknown(self):
        response = self.client.post(
            "/bridge/mt5/snapshot",
            json=_bridge_snapshot(entry_block=None),
            headers={"X-TA-Bridge-Token": BRIDGE_TOKEN},
        )
        self.assertEqual(response.status_code, 200, response.text)
        state = self.client.get("/state", headers=self.headers)
        self.assertIsNone(state.json()["monitoring"]["entry_block"])

    def test_stale_bridge_data_is_reported_unavailable(self):
        response = self.client.post(
            "/bridge/mt5/snapshot",
            json=_bridge_snapshot(),
            headers={"X-TA-Bridge-Token": BRIDGE_TOKEN},
        )
        self.assertEqual(response.status_code, 200)

        from app import dashboard as dashboard_module

        received = app.state.ta_mt5_bridge_received_at
        with patch.object(dashboard_module.time, "monotonic", return_value=received + 20):
            state = self.client.get("/state", headers=self.headers)
        self.assertEqual(state.status_code, 200)
        monitoring = state.json()["monitoring"]
        self.assertFalse(monitoring["available"])
        self.assertIn("stale", monitoring["source_status"])
        self.assertIsNone(monitoring["floating_pnl_usd"])

    def test_monitor_provider_populates_live_dashboard_fields(self):
        configure_dashboard_provider(
            app,
            lambda: {
                "available": True,
                "source_status": "MT5 bridge connected",
                "floating_pnl_usd": -120.5,
                "entry_block": True,
                "ea_heartbeat_age_seconds": 2.0,
                "equity_usd": 10_000.0,
                "margin_usd": 500.0,
                "plan_1": {
                    "status": "MONITORING",
                    "active_signals": 1,
                    "target_levels": [2350.5],
                    "tranche_status": "1 pending",
                },
                "plan_2": {
                    "status": "ACTIVE",
                    "setup_state": "OB RETEST",
                    "retest_zone": [2340.0, 2342.0],
                    "execution_status": "1 filled",
                },
                "tranches": [
                    {
                        "tranche_index": 1,
                        "strategy_plan": "PLAN_2_SMC_RETEST",
                        "symbol": "XAUUSD",
                        "action": "BUY",
                        "volume": 0.1,
                        "entry_price": 2341.25,
                        "pnl_usd": 12.5,
                        "status": "FILLED",
                    }
                ],
            },
        )
        response = self.client.get("/state", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()["monitoring"]
        self.assertTrue(data["available"])
        self.assertEqual(data["floating_pnl_usd"], -120.5)
        self.assertTrue(data["entry_block"])
        self.assertEqual(data["plan_2"]["setup_state"], "OB RETEST")
        self.assertEqual(data["tranches"][0]["entry_price"], 2341.25)

    def test_provider_errors_and_invalid_tranche_count_return_explicit_unavailable_state(self):
        configure_dashboard_provider(app, lambda: (_ for _ in ()).throw(RuntimeError("bridge offline")))
        response = self.client.get("/state", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["monitoring"]["available"])
        self.assertIn("provider failed", response.json()["monitoring"]["source_status"])

        configure_dashboard_provider(
            app,
            lambda: {
                "available": True,
                "tranches": [
                    {
                        "tranche_index": index,
                        "strategy_plan": "PLAN_2_SMC_RETEST",
                        "symbol": "XAUUSD",
                        "action": "BUY",
                        "volume": 0.01,
                        "status": "PENDING",
                    }
                    for index in range(1, 7)
                ],
            },
        )
        response = self.client.get("/state", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["monitoring"]["available"])
        self.assertIn("provider failed", response.json()["monitoring"]["source_status"])


if __name__ == "__main__":
    unittest.main()
