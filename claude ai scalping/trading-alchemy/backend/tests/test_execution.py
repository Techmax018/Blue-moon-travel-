import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.execution import ExecutionGateway, PaperBroker  # noqa: E402
from app.main import app  # noqa: E402
from app.dashboard import receive_mt5_snapshot  # noqa: E402
from app.routers.execution import ExecutionRuntime, configure_execution_runtime  # noqa: E402
from app.risk import RiskConfig, SystemState  # noqa: E402
from app.state import OPERATOR_STATE  # noqa: E402
from app.strategy import StrategyConfig  # noqa: E402
from tests.fixtures import gold_spec, htf_uptrend, ltf_long  # noqa: E402


TOKEN = "execution-test-token-with-more-than-32-characters"
MAGIC = 260001


def _healthy_system():
    return SystemState(
        mode="paper",
        live_trading_enabled=False,
        kill_switch=False,
        broker_connected=True,
        risk_state_verified=True,
        data_age_s=0.0,
        ea_heartbeat_ok=True,
        basket_liquidating=False,
    )


def _candle_payload(candles):
    return [
        {
            "time": candle.time.isoformat(),
            "open": candle.open,
            "high": candle.high,
            "low": candle.low,
            "close": candle.close,
            "volume": candle.volume,
        }
        for candle in candles
    ]


def _payload(tranches=None, **overrides):
    body = {
        "strategy_plan": "PLAN_2_SMC_RETEST",
        "symbol": "XAUUSD",
        "tranches": tranches or [
            {
                "tranche_index": index,
                "symbol": "XAUUSD",
                "action": "BUY",
                "volume": 0.05,
                "target_price": 111.0,
            }
            for index in range(1, 6)
        ],
        "magic_number": MAGIC,
        "max_basket_risk_usd": 500.0,
        "htf": _candle_payload(htf_uptrend()),
        "ltf": _candle_payload(ltf_long()),
    }
    body.update(overrides)
    return body


class TestExecutionRoutes(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"TA_API_TOKEN": TOKEN})
        self.env.start()
        self.client = TestClient(app)
        OPERATOR_STATE.update(mode="paper", kill_switch=False, live_trading_enabled=False)
        self.broker = PaperBroker(10_000.0, {"XAUUSD": gold_spec()})
        self.gateway = ExecutionGateway(self.broker, MAGIC)
        self.runtime = ExecutionRuntime(
            broker=self.broker,
            gateway=self.gateway,
            specs={"XAUUSD": gold_spec()},
            risk_config=RiskConfig(),
            strategy_config=StrategyConfig(),
            system_state_provider=_healthy_system,
            day_start_equity_provider=lambda: 10_000.0,
        )
        configure_execution_runtime(app, self.runtime, lambda: 0.0)
        self.headers = {"Authorization": f"Bearer {TOKEN}"}

    def tearDown(self):
        for name in (
            "ta_execution_runtime",
            "ta_entry_block_provider",
            "ta_mt5_bridge_snapshot",
            "ta_mt5_bridge_received_at",
        ):
            if hasattr(app.state, name):
                delattr(app.state, name)
        self.client.close()
        self.env.stop()

    def test_five_tranches_pass_strategy_risk_and_idempotent_gateway(self):
        response = self.client.post("/execute/scale-in", json=_payload(), headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["status"], "SUBMITTED")
        self.assertEqual(len(result["tickets"]), 5)
        self.assertEqual(len(self.broker.pending_orders(MAGIC)), 5)
        self.assertLessEqual(result["submitted_volume"], 0.55)
        self.assertLessEqual(result["risk_to_stop_usd"], 500.0)

        retry = self.client.post("/execute/scale-in", json=_payload(), headers=self.headers)
        self.assertEqual(retry.status_code, 200, retry.text)
        self.assertEqual(retry.json()["tickets"], result["tickets"])
        self.assertEqual(len(self.broker.pending_orders(MAGIC)), 5)

    def test_six_tranches_rejected(self):
        tranches = _payload()["tranches"] + [
            {
                "tranche_index": 6,
                "symbol": "XAUUSD",
                "action": "BUY",
                "volume": 0.01,
                "target_price": 111.0,
            }
        ]
        response = self.client.post(
            "/execute/scale-in",
            json=_payload(tranches=tranches),
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.broker.pending_orders(MAGIC), [])

    def test_cumulative_volume_over_hard_limit_rejected(self):
        tranches = _payload()["tranches"]
        for tranche in tranches:
            tranche["volume"] = 0.12
        response = self.client.post(
            "/execute/scale-in",
            json=_payload(tranches=tranches),
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 422)
        self.assertIn("0.55", response.text)

    def test_validation_rejects_duplicate_indexes_mixed_actions_and_bad_target(self):
        tranches = _payload()["tranches"]
        tranches[1]["tranche_index"] = tranches[0]["tranche_index"]
        response = self.client.post("/execute/scale-in", json=_payload(tranches), headers=self.headers)
        self.assertEqual(response.status_code, 422)

        tranches = _payload()["tranches"]
        tranches[1]["action"] = "SELL"
        response = self.client.post("/execute/scale-in", json=_payload(tranches), headers=self.headers)
        self.assertEqual(response.status_code, 422)

        tranches = _payload()["tranches"]
        tranches[0]["target_price"] = 112.0
        response = self.client.post("/execute/scale-in", json=_payload(tranches), headers=self.headers)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.broker.pending_orders(MAGIC), [])

    def test_unauthenticated_request_is_rejected(self):
        response = self.client.post("/execute/scale-in", json=_payload())
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.broker.pending_orders(MAGIC), [])

        response = self.client.post(
            "/execute/scale-in",
            json=_payload(),
            headers={"Authorization": "Bearer invalid-token"},
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.broker.pending_orders(MAGIC), [])

    def test_missing_bridge_or_runtime_fails_closed(self):
        delattr(app.state, "ta_entry_block_provider")
        response = self.client.post("/execute/scale-in", json=_payload(), headers=self.headers)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(self.broker.pending_orders(MAGIC), [])

        configure_execution_runtime(app, self.runtime, lambda: 0.0)
        delattr(app.state, "ta_execution_runtime")
        response = self.client.post("/execute/scale-in", json=_payload(), headers=self.headers)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(self.broker.pending_orders(MAGIC), [])

    def test_basket_guard_entry_block_rejects_request(self):
        configure_execution_runtime(app, self.runtime, lambda: 1.0)
        response = self.client.post("/execute/scale-in", json=_payload(), headers=self.headers)
        self.assertEqual(response.status_code, 423)
        self.assertEqual(self.broker.pending_orders(MAGIC), [])

    def test_bridge_snapshot_entry_block_is_used_when_no_direct_provider_is_configured(self):
        delattr(app.state, "ta_entry_block_provider")
        app.state.ta_mt5_bridge_snapshot = {
            "entry_block": True,
            "ea_heartbeat_age_seconds": 1.0,
        }
        import time

        app.state.ta_mt5_bridge_received_at = time.monotonic()
        response = self.client.post("/execute/scale-in", json=_payload(), headers=self.headers)
        self.assertEqual(response.status_code, 423)
        self.assertEqual(self.broker.pending_orders(MAGIC), [])

    def test_plan_one_is_blocked_until_its_strategy_exists(self):
        response = self.client.post(
            "/execute/plan-1-fib-fvg",
            json=_payload(strategy_plan="PLAN_1_FIB_FVG"),
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 501)
        self.assertIn("deterministic strategy", response.text)
        self.assertEqual(self.broker.pending_orders(MAGIC), [])

    def test_plan_two_dedicated_route_submits_via_pipeline(self):
        response = self.client.post(
            "/execute/plan-2-smc-retest",
            json=_payload(tranches=_payload()["tranches"][:1]),
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(len(response.json()["tickets"]), 1)
        self.assertEqual(len(self.broker.pending_orders(MAGIC)), 1)

    def test_risk_gate_and_magic_number_are_enforced(self):
        blocked = replace(_healthy_system(), kill_switch=True)
        self.runtime = replace(self.runtime, system_state_provider=lambda: blocked)
        configure_execution_runtime(app, self.runtime, lambda: 0.0)
        response = self.client.post("/execute/plan-2-smc-retest", json=_payload(), headers=self.headers)
        self.assertEqual(response.status_code, 409)
        self.assertIn("kill switch", response.text)

        configure_execution_runtime(app, self.runtime, lambda: 0.0)
        response = self.client.post(
            "/execute/plan-2-smc-retest",
            json=_payload(magic_number=MAGIC + 1),
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.broker.pending_orders(MAGIC), [])

    def test_operator_kill_switch_blocks_orders_even_if_runtime_snapshot_is_clear(self):
        OPERATOR_STATE["kill_switch"] = True
        response = self.client.post("/execute/scale-in", json=_payload(), headers=self.headers)
        self.assertEqual(response.status_code, 409)
        self.assertIn("kill switch", response.text)
        self.assertEqual(self.broker.pending_orders(MAGIC), [])


if __name__ == "__main__":
    unittest.main()
