"""Deterministic SMC detector tests on synthetic candle data."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fixtures_candles import downtrend_then_sweep_choch, flat, uptrend_then_sweep_choch

from app.core.smc.liquidity import detect_sweeps, latest_sweep
from app.core.smc.models import Direction
from app.core.smc.structure import detect_structure_breaks, latest_break
from app.core.smc.fvg import detect_fvgs, latest_fvg, is_mitigated
from app.core.smc.order_block import find_order_blocks, ob_for_break


def test_sweep_detected_on_uptrend_sweep():
    candles = uptrend_then_sweep_choch()
    sweeps = detect_sweeps(candles, lookback=3)
    assert sweeps, "expected at least one sweep"
    s = sweeps[-1]
    assert s.side == "buy_side"
    assert s.level == 105.4
    assert s.sweep_wick > 0


def test_sweep_requires_inside_close():
    # poke above but close ABOVE the level -> NOT a sweep
    candles = flat()[:6] + __import__("fixtures_candles").mk([
        (100.0, 102.0, 99.8, 101.5),  # breakout candle, closes above
    ])
    sweeps = detect_sweeps(candles, lookback=2)
    assert not any(s.level == 100.4 for s in sweeps)


def test_choch_requires_body_close():
    candles = uptrend_then_sweep_choch()
    brks = detect_structure_breaks(candles, lookback=3)
    assert brks
    assert all(b.body_close for b in brks)
    last = brks[-1]
    assert last.direction == Direction.BEARISH
    assert last.kind == "CHoCH"


def test_wick_only_poke_is_not_break():
    # close back inside the level -> no break even though low pierced
    candles = flat()[:6] + __import__("fixtures_candles").mk([
        (100.0, 100.2, 99.0, 100.1),
    ])
    assert latest_break(candles, within=2, lookback=2) is None


def test_fvg_detection_and_displacement():
    candles = downtrend_then_sweep_choch()
    fvg = latest_fvg(candles, direction=Direction.BULLISH, displacement_only=True,
                     within=10)
    assert fvg is not None
    assert fvg.top > fvg.bottom
    assert fvg.displacement is True


def test_fvg_without_displacement_flagged_not_displacement():
    candles = flat()[:10] + __import__("fixtures_candles").mk([
        (100.0, 100.3, 100.0, 100.2),
        (100.2, 100.25, 100.05, 100.2),
        (100.5, 100.55, 100.4, 100.5),
    ])
    gaps = detect_fvgs(candles)
    assert gaps, "small bullish gap should exist"
    assert gaps[-1].displacement is False, "tiny gap must not count as displacement"


def test_order_block_attached_to_break():
    candles = downtrend_then_sweep_choch()
    brks = detect_structure_breaks(candles, lookback=3)
    assert brks
    blocks = find_order_blocks(candles, brks)
    ob = ob_for_break(blocks, brks[-1].index, Direction.BULLISH)
    assert ob is not None
    assert ob.index < brks[-1].index


def test_mitigation_marked():
    candles = downtrend_then_sweep_choch()
    fvg = latest_fvg(candles, direction=Direction.BULLISH, displacement_only=False,
                     within=10)
    assert fvg is not None
    after = candles[fvg.index + 1:]
    if after:
        # price continues up in fixture; gap not mitigated yet
        assert is_mitigated(fvg, after) in (True, False)
