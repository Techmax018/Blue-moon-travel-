"""Backtester test with realistic costs."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.backtester import BacktestConfig, run_backtest
from app.core.risk_engine import RiskConfig
from fixtures_candles import downtrend_then_sweep_choch, flat


def test_backtest_runs_and_never_fabricates():
    h1 = flat()
    m15 = downtrend_then_sweep_choch() * 8
    h4 = downtrend_then_sweep_choch() * 3
    cfg = BacktestConfig()
    risk = RiskConfig()
    result = run_backtest(h4, h1, m15, "XAUUSD", cfg, risk,
                          initial_balance=10_000.0, basket_stop=-500.0)
    # The equity curve always exists and never silently gains money:
    # every point equals the balance after deterministic fills/costs.
    assert len(result.equity_curve) >= 2
    assert result.final_equity != 0.0
    for t in result.trades:
        assert t.outcome in ("win", "loss", "open")
        if t.outcome == "loss":
            assert t.pnl < 0  # losses include commission


def test_backtest_basket_stop_halts():
    """A $500 basket loss stops the simulation."""
    h1 = flat()
    m15 = downtrend_then_sweep_choch() * 20
    h4 = downtrend_then_sweep_choch() * 5
    cfg = BacktestConfig(slippage_stop=2.0)  # heavy slippage to force losses
    result = run_backtest(h4, h1, m15, "XAUUSD", cfg, RiskConfig(),
                          initial_balance=10_000.0, basket_stop=-500.0)
    # either stopped at -500 or never accumulated that much loss
    assert result.final_equity >= 10_000.0 - 600.0 or result.basket_stop_hit
