"""Run from backend/:  python3 -m unittest discover -s tests -v"""
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.backtest import BacktestConfig, run_backtest  # noqa: E402
from app.data import load_csv, resample_time, synthetic_series  # noqa: E402
from app.models import Candle, Direction  # noqa: E402
from app.mt5_broker import MT5Broker, MT5Error  # noqa: E402
from app.risk import RiskConfig  # noqa: E402
from tests.fixtures import T0, gold_spec, htf_uptrend, ltf_long  # noqa: E402


def _htf_history():
    """HTF bars shifted 30 days earlier so every one is complete before the LTF scenario."""
    return [Candle(c.time - timedelta(days=30), c.open, c.high, c.low, c.close, c.volume)
            for c in htf_uptrend()]


def _bar(i, o, h, l, c):
    return Candle(T0 + timedelta(minutes=15 * i), o, h, l, c, 100.0)


def scenario(extra):
    """Fixture LTF scenario (setup forms by bar 15) plus extra bars starting at index 18."""
    return ltf_long() + [_bar(18 + k, *b) for k, b in enumerate(extra)]


def cfg(**kw):
    base = dict(spread=0.0, commission_per_lot=0.0, slippage=0.0, order_expiry_bars=48,
                starting_equity=10_000.0)
    base.update(kw)
    return BacktestConfig(**base)


class TestBacktestFills(unittest.TestCase):
    def test_take_profit_trade_pnl_matches_hand_calculation(self):
        # Fill bar 18 trades down to the 100.75 entry. Bar 19 reaches the 111 target.
        data = scenario([(100.9, 101.0, 100.6, 100.9), (100.9, 112.0, 100.8, 111.5)])
        res = run_backtest(data, gold_spec(), cfg(), htf=_htf_history())
        self.assertEqual(len(res.trades), 1, res.outcomes)
        t = res.trades[0]
        self.assertEqual(t.reason, "TAKE_PROFIT")
        self.assertAlmostEqual(t.entry, 100.75, places=6)
        self.assertAlmostEqual(t.volume, 0.34, places=6)     # 0.5% of 10k over a 1.45 stop
        # (111 - 100.75) / 0.01 * 1.0 * 0.34 = 348.5
        self.assertAlmostEqual(t.pnl, 348.5, places=1)
        self.assertAlmostEqual(t.r_multiple, t.pnl / 50.0, places=2)
        self.assertGreater(res.metrics["expectancy_r"], 0)

    def test_stop_loss_is_about_minus_one_r(self):
        data = scenario([(100.9, 101.0, 100.6, 100.9), (100.0, 100.2, 99.0, 99.1)])
        res = run_backtest(data, gold_spec(), cfg(), htf=_htf_history())
        self.assertEqual(len(res.trades), 1)
        t = res.trades[0]
        self.assertEqual(t.reason, "STOP_LOSS")
        self.assertAlmostEqual(t.stop, 99.304, places=2)   # 99.5 sweep low minus 0.1 * ATR
        self.assertAlmostEqual(t.exit, t.stop, places=6)     # gap-free stop fills at the stop
        self.assertLess(t.pnl, 0)
        self.assertAlmostEqual(t.r_multiple, -1.0, delta=0.05)

    def test_stop_and_target_same_bar_assumes_stop_first(self):
        data = scenario([(100.9, 101.0, 100.6, 100.9), (100.9, 112.0, 99.0, 100.0)])
        res = run_backtest(data, gold_spec(), cfg(), htf=_htf_history())
        self.assertEqual(res.trades[0].reason, "STOP_LOSS")

    def test_spread_prevents_fill_that_bid_alone_would_give(self):
        # Bid low 100.6 touches the 100.75 entry, but the ask (100.9) does not.
        data = scenario([(100.9, 101.0, 100.6, 100.9)])
        res = run_backtest(data, gold_spec(), cfg(spread=0.30), htf=_htf_history())
        self.assertEqual(res.trades, [])
        self.assertNotIn("FILLED", res.outcomes)

    def test_pending_order_expires(self):
        data = scenario([(101.0, 101.2, 101.0, 101.1)] * 6)
        res = run_backtest(data, gold_spec(), cfg(order_expiry_bars=3), htf=_htf_history())
        self.assertEqual(res.trades, [])
        self.assertEqual(res.outcomes.get("EXPIRED"), 1)

    def test_basket_stop_triggers_intrabar_at_minus_500(self):
        # 4.13 lots from 6% risk. Bar 19 low 99.5 is -516 at the worst price, above the 99.3 stop.
        data = scenario([(100.9, 101.0, 100.6, 100.9), (100.5, 101.5, 99.5, 100.0)])
        res = run_backtest(data, gold_spec(),
                           cfg(risk=RiskConfig(risk_per_trade_pct=6.0, max_total_open_risk_pct=10.0)),
                           htf=_htf_history())
        self.assertEqual(len(res.trades), 1, res.blocked_reasons)
        self.assertEqual(res.trades[0].reason, "BASKET_STOP")
        self.assertLessEqual(res.trades[0].pnl, -500.0)

    def test_commission_reduces_pnl(self):
        data = scenario([(100.9, 101.0, 100.6, 100.9), (100.9, 112.0, 100.8, 111.5)])
        free = run_backtest(data, gold_spec(), cfg(), htf=_htf_history()).trades[0].pnl
        paid = run_backtest(data, gold_spec(), cfg(commission_per_lot=7.0), htf=_htf_history()).trades[0].pnl
        self.assertAlmostEqual(free - paid, 7.0 * 0.34, places=6)

    def test_setup_is_placed_at_most_once(self):
        # Several bars evaluate the same setup. Only one order should ever be placed.
        data = scenario([(101.0, 101.2, 101.0, 101.1)] * 3)
        res = run_backtest(data, gold_spec(), cfg(order_expiry_bars=2), htf=_htf_history())
        self.assertEqual(res.outcomes.get("EXPIRED"), 1)
        self.assertEqual(res.trades, [])

    def test_equity_curve_has_one_point_per_bar(self):
        data = scenario([(100.9, 101.0, 100.6, 100.9), (100.9, 112.0, 100.8, 111.5)])
        res = run_backtest(data, gold_spec(), cfg(), htf=_htf_history())
        self.assertEqual(len(res.equity_curve), len(data))


class TestBacktestSmoke(unittest.TestCase):
    def test_runs_end_to_end_on_synthetic_data(self):
        # SYNTHETIC data: checks the pipeline runs and the output is well-formed. Says nothing about edge.
        data = synthetic_series(2500, seed=7)
        res = run_backtest(data, gold_spec(), BacktestConfig(), data_note="SYNTHETIC")
        self.assertEqual(len(res.equity_curve), len(data))
        self.assertIn("final_equity", res.metrics)
        self.assertEqual(res.data_note, "SYNTHETIC")
        for t in res.trades:
            self.assertIn(t.reason, {"STOP_LOSS", "TAKE_PROFIT", "BASKET_STOP", "END_OF_DATA"})


class TestDataLoading(unittest.TestCase):
    def test_mt5_tab_export_parses(self):
        text = ("<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>\n"
                "2026.01.05\t09:00:00\t2000.5\t2001.0\t1999.5\t2000.8\t120\t0\t30\n"
                "2026.01.05\t09:15:00\t2000.8\t2002.0\t2000.0\t2001.5\t150\t0\t30\n")
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as fh:
            fh.write(text)
            path = fh.name
        try:
            bars = load_csv(path)
        finally:
            os.unlink(path)
        self.assertEqual(len(bars), 2)
        self.assertEqual(bars[0].time, datetime(2026, 1, 5, 9, 0))
        self.assertEqual(bars[1].close, 2001.5)

    def test_rejects_inconsistent_ohlc(self):
        text = "time,open,high,low,close\n2026-01-05 09:00,10,9,8,9.5\n"
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as fh:
            fh.write(text)
            path = fh.name
        try:
            with self.assertRaises(ValueError):
                load_csv(path)
        finally:
            os.unlink(path)

    def test_resample_is_clock_aligned(self):
        bars = [_bar(i, 100 + i, 101 + i, 99 + i, 100.5 + i) for i in range(20)]
        h4 = resample_time(bars, 60)  # 15-min bars -> hourly
        self.assertEqual(h4[0].time, T0)
        self.assertEqual(h4[0].open, 100)
        self.assertEqual(h4[0].close, 103.5)   # close of the 4th bar in the first hour
        self.assertEqual(h4[0].high, 104)


class FakeMT5:
    POSITION_TYPE_BUY, POSITION_TYPE_SELL = 0, 1
    ORDER_TYPE_BUY, ORDER_TYPE_SELL = 0, 1
    ORDER_TYPE_BUY_LIMIT, ORDER_TYPE_SELL_LIMIT = 2, 3
    TRADE_ACTION_DEAL, TRADE_ACTION_PENDING, TRADE_ACTION_REMOVE = 1, 5, 8
    TRADE_RETCODE_DONE = 10009
    ORDER_TIME_GTC = 0
    ORDER_FILLING_FOK, ORDER_FILLING_IOC, ORDER_FILLING_RETURN = 0, 1, 2

    def __init__(self):
        self.requests, self.positions_db, self.orders_db, self.deals_db = [], [], [], []
        self.next_ticket = 5000
        self.bid, self.ask = 100.0, 100.3
        self.retcode = self.TRADE_RETCODE_DONE

    def initialize(self, **kw):
        return True

    def login(self, *a, **kw):
        return True

    def shutdown(self):
        pass

    def last_error(self):
        return (0, "ok")

    def account_info(self):
        return SimpleNamespace(equity=10_000.0)

    def positions_get(self, ticket=None, **kw):
        return [p for p in self.positions_db if ticket is None or p.ticket == ticket]

    def orders_get(self, **kw):
        return list(self.orders_db)

    def symbol_info(self, symbol):
        return SimpleNamespace(volume_min=0.01, volume_max=100.0, volume_step=0.01,
                               trade_tick_size=0.01, trade_tick_value=1.0)

    def symbol_info_tick(self, symbol):
        return SimpleNamespace(bid=self.bid, ask=self.ask)

    def history_deals_get(self, start, end):
        return list(self.deals_db)

    def order_send(self, req):
        self.requests.append(req)
        if self.retcode != self.TRADE_RETCODE_DONE:
            return SimpleNamespace(retcode=self.retcode, order=0)
        if req["action"] == self.TRADE_ACTION_PENDING:
            t = self.next_ticket
            self.next_ticket += 1
            self.orders_db.append(SimpleNamespace(
                ticket=t, symbol=req["symbol"], type=req["type"], volume_current=req["volume"],
                price_open=req["price"], sl=req["sl"], tp=req["tp"], magic=req["magic"],
                comment=req["comment"]))
            return SimpleNamespace(retcode=self.TRADE_RETCODE_DONE, order=t)
        if req["action"] == self.TRADE_ACTION_REMOVE:
            self.orders_db = [o for o in self.orders_db if o.ticket != req["order"]]
            return SimpleNamespace(retcode=self.TRADE_RETCODE_DONE, order=req["order"])
        if req["action"] == self.TRADE_ACTION_DEAL:
            self.positions_db = [p for p in self.positions_db if p.ticket != req["position"]]
            return SimpleNamespace(retcode=self.TRADE_RETCODE_DONE, order=req["position"])
        return SimpleNamespace(retcode=10030, order=0)


class TestMT5Adapter(unittest.TestCase):
    def setUp(self):
        self.fake = FakeMT5()

    def _broker(self, allow=True):
        return MT5Broker(self.fake, allow_orders=allow)

    def test_orders_disabled_by_default(self):
        b = MT5Broker(self.fake)
        with self.assertRaises(MT5Error):
            b.place_limit("XAUUSD", Direction.LONG, 0.1, 100, 99, 103, 7, "TA:x")
        self.assertEqual(self.fake.requests, [])

    def test_place_limit_builds_correct_request(self):
        t = self._broker().place_limit("XAUUSD", Direction.LONG, 0.349, 100.75, 99.3, 111.0, 7, "TA:abc")
        req = self.fake.requests[-1]
        self.assertEqual(req["type"], FakeMT5.ORDER_TYPE_BUY_LIMIT)
        self.assertEqual(req["action"], FakeMT5.TRADE_ACTION_PENDING)
        self.assertAlmostEqual(req["volume"], 0.34)            # floored to the 0.01 step
        self.assertEqual((req["price"], req["sl"], req["tp"], req["magic"]), (100.75, 99.3, 111.0, 7))
        self.assertEqual(t, 5000)

    def test_short_uses_sell_limit(self):
        self._broker().place_limit("XAUUSD", Direction.SHORT, 0.1, 99.25, 100.7, 89.0, 7, "TA:s")
        self.assertEqual(self.fake.requests[-1]["type"], FakeMT5.ORDER_TYPE_SELL_LIMIT)

    def test_same_comment_is_not_resent(self):
        b = self._broker()
        t1 = b.place_limit("XAUUSD", Direction.LONG, 0.1, 100.75, 99.3, 111.0, 7, "TA:dup")
        t2 = b.place_limit("XAUUSD", Direction.LONG, 0.1, 100.75, 99.3, 111.0, 7, "TA:dup")
        self.assertEqual(t1, t2)
        self.assertEqual(len([r for r in self.fake.requests if r["action"] == FakeMT5.TRADE_ACTION_PENDING]), 1)

    def test_rejected_order_raises(self):
        self.fake.retcode = 10019
        with self.assertRaises(MT5Error):
            self._broker().place_limit("XAUUSD", Direction.LONG, 0.1, 100.75, 99.3, 111.0, 7, "TA:r")

    def test_volume_below_minimum_raises(self):
        with self.assertRaises(MT5Error):
            self._broker()._normalise_volume("XAUUSD", 0.001)

    def test_positions_filtered_by_magic_and_direction_mapped(self):
        self.fake.positions_db = [
            SimpleNamespace(ticket=1, symbol="XAUUSD", type=1, volume=0.2, price_open=100, sl=101,
                            tp=95, profit=3.0, swap=-0.1, magic=7, comment="x"),
            SimpleNamespace(ticket=2, symbol="XAUUSD", type=0, volume=0.2, price_open=100, sl=99,
                            tp=105, profit=1.0, swap=0.0, magic=999, comment="y"),
        ]
        ps = self._broker().positions(7)
        self.assertEqual([p.ticket for p in ps], [1])
        self.assertEqual(ps[0].direction, Direction.SHORT)

    def test_close_buy_position_sells_at_bid(self):
        self.fake.positions_db = [SimpleNamespace(ticket=9, symbol="XAUUSD", type=0, volume=0.5,
                                                  price_open=100, sl=0, tp=0, profit=0, swap=0,
                                                  magic=7, comment="")]
        self.assertTrue(self._broker().close_position(9))
        req = self.fake.requests[-1]
        self.assertEqual(req["type"], FakeMT5.ORDER_TYPE_SELL)
        self.assertEqual(req["price"], self.fake.bid)
        self.assertEqual(req["position"], 9)

    def test_closed_items_exclude_other_magic(self):
        self.fake.deals_db = [
            SimpleNamespace(magic=7, profit=50.0, swap=1.0, commission=-7.0),
            SimpleNamespace(magic=999, profit=500.0, swap=0.0, commission=0.0),
        ]
        items = self._broker().closed_items(7)
        self.assertEqual(len(items), 1)
        self.assertAlmostEqual(items[0].total, 50.0 + 1.0 - 7.0)


if __name__ == "__main__":
    unittest.main()
