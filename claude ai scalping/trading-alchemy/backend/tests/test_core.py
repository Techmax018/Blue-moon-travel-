"""Run from backend/:  python3 -m unittest discover -s tests -v"""
import sys
import os
import unittest
from dataclasses import replace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.basket import BasketAction, BasketConfig, basket_net_pnl, decide_basket_action, liquidate  # noqa: E402
from app.engine import basket_cycle, run_cycle  # noqa: E402
from app.execution import ExecutionGateway, PaperBroker  # noqa: E402
from app.models import Bias, Candle, DecisionStatus, Direction, PnlItem  # noqa: E402
from app.risk import AccountState, RiskConfig, SystemState, authorize, position_volume  # noqa: E402
from app.smc import atr, classify_bias, find_swings, latest_sweep, to_space  # noqa: E402
from app.strategy import StrategyConfig, evaluate  # noqa: E402
from tests.fixtures import (gold_spec, htf_downtrend, htf_uptrend, ltf_long, ltf_short,  # noqa: E402
                            T0)


def healthy_system(**overrides):
    base = dict(mode="paper", live_trading_enabled=False, kill_switch=False,
                broker_connected=True, risk_state_verified=True, data_age_s=5.0,
                ea_heartbeat_ok=True, basket_liquidating=False)
    base.update(overrides)
    return SystemState(**base)


class TestSMC(unittest.TestCase):
    def test_htf_uptrend_is_bullish_and_downtrend_bearish(self):
        self.assertEqual(classify_bias(htf_uptrend(), 3), Bias.BULLISH)
        self.assertEqual(classify_bias(htf_downtrend(), 3), Bias.BEARISH)

    def test_swings_are_confirmed_without_lookahead(self):
        for s in find_swings(ltf_long(), 2):
            self.assertEqual(s.confirmed_at, s.index + 2)

    def test_sweep_detected_at_expected_candle(self):
        c = ltf_long()
        swings = find_swings(c, 2)
        a = atr(c, 14)
        sw = latest_sweep(c, swings, 50, a)
        self.assertIsNotNone(sw)
        self.assertEqual(sw.index, 9)
        self.assertEqual(sw.swept.price, 100.0)

    def test_atr_is_positive(self):
        self.assertGreater(atr(ltf_long(), 14), 0)


class TestStrategy(unittest.TestCase):
    def test_long_setup_eligible_with_all_conditions(self):
        d = evaluate("XAUUSD", Direction.LONG, htf_uptrend(), ltf_long())
        self.assertEqual(d.status, DecisionStatus.ELIGIBLE, d.reasons)
        s = d.setup
        self.assertAlmostEqual(s.entry, 100.75, places=6)     # OB midpoint
        self.assertLess(s.stop, s.entry)
        self.assertGreater(s.target, s.entry)
        self.assertAlmostEqual(s.target, 111.0, places=6)     # external liquidity
        self.assertGreaterEqual(s.rr, 3.0)
        self.assertEqual(s.order_block, (100.5, 101.0))
        self.assertEqual(d.evidence["score_note"], "heuristic evidence score, not a probability of profit")

    def test_short_is_exact_mirror_of_long(self):
        d = evaluate("XAUUSD", Direction.SHORT, htf_downtrend(), ltf_short())
        self.assertEqual(d.status, DecisionStatus.ELIGIBLE, d.reasons)
        self.assertAlmostEqual(d.setup.entry, 200 - 100.75, places=6)
        self.assertAlmostEqual(d.setup.target, 200 - 111.0, places=6)
        self.assertGreater(d.setup.stop, d.setup.entry)

    def test_htf_misalignment_stands_by(self):
        d = evaluate("XAUUSD", Direction.LONG, htf_downtrend(), ltf_long())
        self.assertEqual(d.status, DecisionStatus.STANDBY)
        self.assertIn("not aligned", d.reasons[0])

    def test_no_sweep_stands_by(self):
        raw = ltf_long()
        # Remove the wick below 100 at candle 9, so there is no liquidity sweep.
        raw[9] = replace(raw[9], low=100.2)
        d = evaluate("XAUUSD", Direction.LONG, htf_uptrend(), raw)
        self.assertEqual(d.status, DecisionStatus.STANDBY)
        self.assertIn("no valid liquidity sweep", d.reasons[0])

    def test_rr_below_minimum_stands_by(self):
        d = evaluate("XAUUSD", Direction.LONG, htf_uptrend(), ltf_long(),
                     StrategyConfig(min_rr=10.0))
        self.assertEqual(d.status, DecisionStatus.STANDBY)
        self.assertIn("RR", d.reasons[0])

    def test_already_traded_entry_stands_by(self):
        raw = ltf_long()
        raw[17] = replace(raw[17], low=100.5)  # later candle trades through the 100.75 entry
        d = evaluate("XAUUSD", Direction.LONG, htf_uptrend(), raw)
        self.assertEqual(d.status, DecisionStatus.STANDBY)
        self.assertIn("already traded", d.reasons[0])

    def test_insufficient_history_stands_by(self):
        d = evaluate("XAUUSD", Direction.LONG, htf_uptrend(), ltf_long()[:10])
        self.assertEqual(d.status, DecisionStatus.STANDBY)


class TestRisk(unittest.TestCase):
    def test_position_volume_rounds_down_and_respects_risk(self):
        # 0.5% of 10,000 = 50. Stop distance 1.45 = 145 ticks of 0.01, worth 145 per lot.
        vol = position_volume(10_000, 0.5, 100.75, 99.30, gold_spec())
        self.assertAlmostEqual(vol, 0.34, places=6)
        self.assertLessEqual(vol * 145, 50.0)

    def test_volume_zero_when_below_minimum_lot(self):
        self.assertEqual(position_volume(100, 0.5, 100.0, 90.0, gold_spec()), 0.0)

    def _eligible(self):
        return evaluate("XAUUSD", Direction.LONG, htf_uptrend(), ltf_long())

    def test_approved_when_all_checks_pass(self):
        acct = AccountState(equity=10_000, day_start_equity=10_000, open_positions=0)
        r = authorize(self._eligible(), acct, healthy_system(), gold_spec(), RiskConfig())
        self.assertTrue(r.approved, r.reasons)
        self.assertAlmostEqual(r.volume, 0.34, places=6)

    def test_every_block_reason_is_reported(self):
        acct = AccountState(equity=9_600, day_start_equity=10_000, open_positions=3)
        sysst = healthy_system(kill_switch=True, broker_connected=False, data_age_s=999,
                               ea_heartbeat_ok=False, basket_liquidating=True)
        r = authorize(self._eligible(), acct, sysst, gold_spec(), RiskConfig())
        self.assertFalse(r.approved)
        joined = " | ".join(r.reasons)
        for needle in ["kill switch", "broker disconnected", "stale", "EA heartbeat",
                       "liquidation", "max open positions", "daily loss"]:
            self.assertIn(needle, joined)

    def test_live_mode_requires_explicit_enable(self):
        acct = AccountState(equity=10_000, day_start_equity=10_000, open_positions=0)
        r = authorize(self._eligible(), acct, healthy_system(mode="live", live_trading_enabled=False),
                      gold_spec(), RiskConfig())
        self.assertFalse(r.approved)
        self.assertIn("live trading not enabled", " ".join(r.reasons))

    def test_duplicate_setup_blocked(self):
        d = self._eligible()
        acct = AccountState(equity=10_000, day_start_equity=10_000, open_positions=0)
        r = authorize(d, acct, healthy_system(), gold_spec(), RiskConfig(), seen_keys=[d.setup.key])
        self.assertIn("duplicate", " ".join(r.reasons))

    def test_standby_never_authorized(self):
        d = evaluate("XAUUSD", Direction.LONG, htf_downtrend(), ltf_long())
        acct = AccountState(equity=10_000, day_start_equity=10_000, open_positions=0)
        self.assertFalse(authorize(d, acct, healthy_system(), gold_spec(), RiskConfig()).approved)


class TestBasket(unittest.TestCase):
    def test_no_double_counting(self):
        open_items = [PnlItem(profit=-100, swap=-2)]
        closed_items = [PnlItem(profit=50, commission=-7, swap=1, fee=-1)]
        self.assertAlmostEqual(basket_net_pnl(open_items, closed_items), -100 - 2 + 50 - 7 + 1 - 1)

    def test_loss_threshold_is_inclusive_at_minus_500(self):
        cfg = BasketConfig(stop_loss_usd=-500)
        self.assertEqual(decide_basket_action(-500.0, cfg), BasketAction.CLOSE_ALL_LOSS)
        self.assertEqual(decide_basket_action(-499.99, cfg), BasketAction.HOLD)

    def test_take_profit_triggers(self):
        cfg = BasketConfig(stop_loss_usd=-500, take_profit_usd=300)
        self.assertEqual(decide_basket_action(300, cfg), BasketAction.CLOSE_ALL_TP)
        self.assertEqual(decide_basket_action(299, cfg), BasketAction.HOLD)

    def test_invalid_config_rejected(self):
        with self.assertRaises(ValueError):
            BasketConfig(stop_loss_usd=500)
        with self.assertRaises(ValueError):
            BasketConfig(stop_loss_usd=-500, take_profit_usd=-1)

    def test_liquidation_cancels_orders_and_verifies_flat(self):
        specs = {"XAUUSD": gold_spec()}
        b = PaperBroker(10_000, specs)
        b.place_limit("XAUUSD", Direction.LONG, 0.1, 100.0, 99.0, 103.0, 7, "x")
        b.on_bar("XAUUSD", high=101, low=99.5, close=100.5)  # fills the limit
        b.place_limit("XAUUSD", Direction.LONG, 0.1, 95.0, 94.0, 99.0, 7, "y")  # stays pending
        r = liquidate(b, 7)
        self.assertTrue(r.flat)
        self.assertEqual(b.positions(7), [])
        self.assertEqual(b.pending_orders(7), [])

    def test_failed_close_is_reported_not_hidden(self):
        specs = {"XAUUSD": gold_spec()}
        b = PaperBroker(10_000, specs)
        t = b.place_limit("XAUUSD", Direction.LONG, 0.1, 100.0, 99.0, 103.0, 7, "x")
        b.on_bar("XAUUSD", high=101, low=99.5, close=100.5)
        b.refuse_close.add(t)
        r = liquidate(b, 7, max_attempts=3)
        self.assertFalse(r.flat)
        self.assertEqual(r.attempts, 3)
        self.assertEqual(r.failed_closes, [t])


class TestExecutionAndEndToEnd(unittest.TestCase):
    def setUp(self):
        self.specs = {"XAUUSD": gold_spec()}
        self.broker = PaperBroker(10_000, self.specs, commission_per_lot=5.0)
        self.gw = ExecutionGateway(self.broker, magic=7)

    def test_limit_fills_only_when_price_trades_through(self):
        self.broker.place_limit("XAUUSD", Direction.LONG, 0.1, 100.0, 99.0, 103.0, 7, "x")
        self.assertEqual(self.broker.on_bar("XAUUSD", 101, 100.5, 100.8), [])
        self.assertEqual(len(self.broker.on_bar("XAUUSD", 101, 99.9, 100.2)), 1)

    def test_commission_counted_once(self):
        self.broker.place_limit("XAUUSD", Direction.LONG, 0.34, 100.0, 99.0, 103.0, 7, "x")
        self.broker.on_bar("XAUUSD", 101, 99.9, 100.0)
        cfg = BasketConfig(stop_loss_usd=-500)
        action, net, _ = basket_cycle(self.broker, self.gw, cfg)
        self.assertEqual(action, BasketAction.HOLD)
        self.assertAlmostEqual(net, -5.0 * 0.34, places=6)

    def test_end_to_end_eligible_setup_reaches_broker_once(self):
        system = healthy_system()
        res = run_cycle("XAUUSD", Direction.LONG, htf_uptrend(), ltf_long(),
                        broker=self.broker, gateway=self.gw, spec=gold_spec(),
                        risk_cfg=RiskConfig(), strat_cfg=StrategyConfig(), system=system,
                        day_start_equity=10_000)
        self.assertIsNotNone(res.ticket)
        self.assertEqual(len(self.broker.pending_orders(7)), 1)

        again = run_cycle("XAUUSD", Direction.LONG, htf_uptrend(), ltf_long(),
                          broker=self.broker, gateway=self.gw, spec=gold_spec(),
                          risk_cfg=RiskConfig(), strat_cfg=StrategyConfig(), system=system,
                          day_start_equity=10_000)
        self.assertIsNone(again.ticket)
        self.assertEqual(len(self.broker.pending_orders(7)), 1)  # still exactly one order
        self.assertTrue(any(e.event in ("risk_rejected",) for e in self.gw.audit))

    def test_disconnected_broker_places_nothing(self):
        res = run_cycle("XAUUSD", Direction.LONG, htf_uptrend(), ltf_long(),
                        broker=self.broker, gateway=self.gw, spec=gold_spec(),
                        risk_cfg=RiskConfig(), strat_cfg=StrategyConfig(),
                        system=healthy_system(broker_connected=False),
                        day_start_equity=10_000)
        self.assertIsNone(res.ticket)
        self.assertEqual(self.broker.pending_orders(7), [])

    def test_basket_stop_triggers_liquidation_at_minus_500(self):
        # 1.0 lot, 0.01 tick worth 1.0: a 5.00 adverse move is -500 USD.
        self.broker.place_limit("XAUUSD", Direction.LONG, 1.0, 100.0, 90.0, 110.0, 7, "x")
        self.broker.on_bar("XAUUSD", 100.5, 99.9, 100.0)   # fill at 100.0
        self.broker.on_bar("XAUUSD", 95.2, 95.0, 95.0)     # floating -500
        action, net, report = basket_cycle(self.broker, self.gw, BasketConfig(stop_loss_usd=-500))
        self.assertEqual(action, BasketAction.CLOSE_ALL_LOSS)
        self.assertAlmostEqual(net, -500.0 - 5.0, places=6)  # floating -500 plus 1.0 lot commission
        self.assertTrue(report.flat)
        self.assertEqual(self.broker.positions(7), [])


if __name__ == "__main__":
    unittest.main()
