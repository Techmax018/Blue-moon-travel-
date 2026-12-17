"""Setup validation tests — the four SMC conditions + STANDBY defaults."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fixtures_candles import downtrend_then_sweep_choch, flat, uptrend_then_sweep_choch

from app.core.smc.setup import build_setup, classify_regime, higher_tf_bias, validate_setup


def test_regime_classification_trend():
    up = uptrend_then_sweep_choch()
    assert classify_regime(up[:7]) in ("bullish", "ranging")
    down = downtrend_then_sweep_choch()
    assert classify_regime(down[:7]) in ("bearish", "ranging")


def test_regime_flat_is_ranging():
    assert classify_regime(flat()) == "ranging"


def test_no_bias_on_ranging_h4():
    assert higher_tf_bias(flat()) is None


def test_build_setup_stanby_on_flat():
    assert build_setup("XAUUSD", flat(), flat(), flat()) is None


def test_build_setup_or_none_on_fixture():
    # Either a complete setup is assembled from the fixture or None —
    # never a half-formed setup.
    setup = build_setup("XAUUSD",
                        downtrend_then_sweep_choch(),
                        downtrend_then_sweep_choch(),
                        downtrend_then_sweep_choch())
    if setup is not None:
        assert setup.direction.value == setup.bias.value
        assert setup.risk_reward >= 3.0
        assert setup.sweep is not None and setup.structure_break is not None
        assert setup.fvg is not None and setup.fvg.displacement
        assert setup.order_block is not None


def test_validate_setup_reports_all_conditions():
    from app.core.smc.models import (
        Direction, FairValueGap, LiquiditySweep, OrderBlock, StructureBreak,
        TradeSetup,
    )
    sweep = LiquiditySweep(index=5, level=105.0, side="buy_side",
                           sweep_wick=0.8, swing_index=4)
    brk = StructureBreak(index=7, direction=Direction.BEARISH,
                         broke_level=100.9, close_price=101.1, kind="CHoCH",
                         body_close=True)
    fvg = FairValueGap(index=6, top=104.2, bottom=102.4,
                       direction=Direction.BEARISH, displacement=True)
    ob = OrderBlock(index=6, top=104.2, bottom=102.4, direction=Direction.BEARISH)
    setup = TradeSetup(
        symbol="XAUUSD", direction=Direction.BEARISH, bias=Direction.BEARISH,
        bias_timeframe="H4", entry_timeframe="M15", sweep=sweep,
        structure_break=brk, fvg=fvg, order_block=ob,
        entry=(104.2 + 102.4) / 2, stop_loss=105.0, take_profit=90.0,
        risk_reward=(103.3 - 90.0) / (105.0 - 103.3),
        invalidation_level=102.4)
    report = validate_setup(setup, min_rr=3.0, require_live_data=False)
    assert report.engine_state in ("ELIGIBLE", "STANDBY")
    for name in ("liquidity_sweep", "mss_choch_body_close",
                 "displacement_fvg", "order_block_valid",
                 "htf_bias_alignment", "min_rr_3.0"):
        assert name in report.passed, f"{name} should pass: {report.failed}"


def test_validate_setup_blocks_on_missing_live_data():
    from app.core.smc.models import (
        Direction, FairValueGap, LiquiditySweep, OrderBlock, StructureBreak,
        TradeSetup,
    )
    sweep = LiquiditySweep(index=5, level=105.0, side="buy_side",
                           sweep_wick=0.8, swing_index=4)
    brk = StructureBreak(index=7, direction=Direction.BEARISH,
                         broke_level=100.9, close_price=101.1, kind="CHoCH",
                         body_close=True)
    fvg = FairValueGap(index=6, top=104.2, bottom=102.4,
                       direction=Direction.BEARISH, displacement=True)
    ob = OrderBlock(index=6, top=104.2, bottom=102.4, direction=Direction.BEARISH)
    setup = TradeSetup(
        symbol="XAUUSD", direction=Direction.BEARISH, bias=Direction.BEARISH,
        bias_timeframe="H4", entry_timeframe="M15", sweep=sweep,
        structure_break=brk, fvg=fvg, order_block=ob,
        entry=103.3, stop_loss=105.0, take_profit=90.0,
        risk_reward=7.8, invalidation_level=102.4)
    report = validate_setup(setup, min_rr=3.0, require_live_data=True,
                            data_is_live=False)
    assert not report.eligible
    assert report.engine_state == "STANDBY"
    assert "live_data_fresh" in report.failed
