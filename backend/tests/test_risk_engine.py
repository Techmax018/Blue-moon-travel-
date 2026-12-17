"""Risk engine tests — the sole order gate."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.models import AccountState, BasketState, Direction, Position
from app.core.risk_engine import (
    RiskBlock, RiskConfig, authorize, basket_status, position_volume,
)


def make_account(**kw):
    defaults = dict(balance=10_000.0, equity=10_000.0, positions=[],
                    pending_orders=[], realized_pnl_today=0.0,
                    connection_alive=True, last_tick_age_seconds=1.0)
    defaults.update(kw)
    return AccountState(**defaults)


def test_position_volume_floors_never_rounds_up():
    vol = position_volume(10_000.0, 1.0, entry=2000.0, stop=1995.0,
                          contract_size=100.0)
    # risk 100 USD; per-lot risk = 5 * 100 = 500 -> 0.2
    assert vol == 0.2


def test_position_volume_rejects_zero_stop():
    import pytest
    with pytest.raises(RiskBlock):
        position_volume(10_000.0, 1.0, 2000.0, 2000.0)


def test_basket_status_thresholds():
    cfg = RiskConfig(basket_stop_loss=-500.0, basket_take_profit=1500.0)
    assert basket_status(BasketState(open_profit=-100.0), cfg) == "active"
    assert basket_status(BasketState(open_profit=-500.0), cfg) == "stop_loss_hit"
    assert basket_status(BasketState(open_profit=-600.0), cfg) == "stop_loss_hit"
    assert basket_status(BasketState(open_profit=1500.0), cfg) == "take_profit_hit"
    assert basket_status(BasketState(open_profit=10.0, liquidating=True), cfg) == "liquidating"


def base_request():
    return {"symbol": "XAUUSD", "entry": 2000.0, "stop": 1995.0,
            "spread_points": 10}


def test_authorize_happy_path():
    cfg = RiskConfig(live_trading=False, mode="backtest")
    d = authorize(base_request(), make_account(), BasketState(), cfg,
                  validation_engine_state="ELIGIBLE", data_is_live=True)
    assert d.authorized
    assert d.position_volume == 0.2
    assert d.engine_state == "AUTHORIZED"


def test_authorize_blocks_when_validation_not_eligible():
    cfg = RiskConfig()
    d = authorize(base_request(), make_account(), BasketState(), cfg,
                  validation_engine_state="STANDBY", data_is_live=True)
    assert not d.authorized
    assert "SMC validation state" in d.reasons[0]


def test_authorize_blocks_live_when_disabled():
    cfg = RiskConfig(mode="live", live_trading=False)
    d = authorize(base_request(), make_account(), BasketState(), cfg,
                  validation_engine_state="ELIGIBLE", data_is_live=True)
    assert not d.authorized


def test_authorize_blocks_stale_data():
    cfg = RiskConfig()
    acc = make_account(last_tick_age_seconds=999.0)
    d = authorize(base_request(), acc, BasketState(), cfg,
                  validation_engine_state="ELIGIBLE", data_is_live=False)
    assert not d.authorized


def test_authorize_blocks_on_basket_stop():
    cfg = RiskConfig(basket_stop_loss=-500.0)
    d = authorize(base_request(), make_account(), BasketState(open_profit=-520.0), cfg,
                  validation_engine_state="ELIGIBLE", data_is_live=True)
    assert not d.authorized
    assert any("basket" in r for r in d.reasons)


def test_authorize_blocks_daily_loss():
    cfg = RiskConfig(daily_loss_limit_pct=5.0)
    acc = make_account(realized_pnl_today=-501.0)
    d = authorize(base_request(), acc, BasketState(), cfg,
                  validation_engine_state="ELIGIBLE", data_is_live=True)
    assert not d.authorized


def test_authorize_blocks_spread():
    cfg = RiskConfig(max_spread_points=50)
    req = base_request()
    req["spread_points"] = 80
    d = authorize(req, make_account(), BasketState(), cfg,
                  validation_engine_state="ELIGIBLE", data_is_live=True)
    assert not d.authorized


def test_authorize_blocks_max_positions():
    cfg = RiskConfig(max_open_positions=1)
    pos = Position(ticket=1, symbol="XAUUSD", direction=Direction.BULLISH,
                   volume=0.1, entry_price=2000, current_price=2001, profit=1.0)
    acc = make_account(positions=[pos])
    d = authorize(base_request(), acc, BasketState(), cfg,
                  validation_engine_state="ELIGIBLE", data_is_live=True)
    assert not d.authorized
