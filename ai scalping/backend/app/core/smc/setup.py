"""Rule-based SMC setup validation — the single source of truth for
whether a setup may become an order.

The AI service may annotate, score and explain, but it can NEVER mark a
setup eligible: only this deterministic validator can. Missing,
conflicting or uncertain conditions always resolve to STANDBY.
"""
from __future__ import annotations

from typing import List, Optional

from .models import (
    Candle, Direction, MarketRegime, TradeSetup, ValidationReport,
)
from .liquidity import latest_sweep
from .structure import latest_break
from .fvg import latest_fvg
from .order_block import find_order_blocks, ob_for_break


def classify_regime(candles: List[Candle], ema_period: int = 20,
                    range_threshold: float = 0.35) -> MarketRegime:
    """Bullish / bearish trend vs ranging vs choppy, using EMA slope and
    the share of candles crossing the EMA."""
    if len(candles) < ema_period + 5:
        return MarketRegime.RANGING
    closes = [c.close for c in candles]
    ema = [closes[0]]
    k = 2 / (ema_period + 1)
    for c in closes[1:]:
        ema.append(c * k + ema[-1] * (1 - k))

    slope = (ema[-1] - ema[-ema_period]) / (ema[-ema_period] or 1.0)
    avg_price = sum(closes[-ema_period:]) / ema_period
    norm_slope = slope / avg_price if avg_price else 0.0
    # a truly flat series (zero price range) is RANGING, not choppy
    price_range = max(closes[-ema_period:]) - min(closes[-ema_period:])
    if avg_price and price_range / avg_price < 0.001:
        return MarketRegime.RANGING
    crossings = sum(
        1 for i in range(len(candles) - ema_period, len(candles))
        if (candles[i].close - ema[i]) * (candles[i - 1].close - ema[i - 1]) < 0
    )
    whipsaw = crossings / ema_period
    atrs = [c.range for c in candles[-ema_period:]]
    body_share = sum(c.body for c in candles[-ema_period:]) / (sum(atrs) or 1.0)

    if whipsaw > 0.5 or body_share < 0.25:
        return MarketRegime.CHOPPY
    if norm_slope > range_threshold * 0.01:
        return MarketRegime.BULLISH
    if norm_slope < -range_threshold * 0.01:
        return MarketRegime.BEARISH
    return MarketRegime.RANGING


def higher_tf_bias(candles_h4: List[Candle]) -> Optional[Direction]:
    regime = classify_regime(candles_h4)
    if regime == MarketRegime.BULLISH:
        return Direction.BULLISH
    if regime == MarketRegime.BEARISH:
        return Direction.BEARISH
    return None  # ranging/choppy -> no bias -> STANDBY


def build_setup(
    symbol: str,
    h4: List[Candle],
    h1: List[Candle],
    m15: List[Candle],
    entry_timeframe: str = "M15",
    min_rr: float = 3.0,
    max_sweep_age_bars: int = 25,
    max_break_age_bars: int = 25,
    entry_at_fvg_mid: bool = True,
) -> Optional[TradeSetup]:
    """Attempt to assemble a complete SMC setup. Returns None when any
    ingredient is missing (STANDBY), never a half-formed setup."""
    bias = higher_tf_bias(h4)
    if bias is None:
        return None

    m1_regime = classify_regime(m15)
    if m1_regime in (MarketRegime.CHOPPY,):
        return None
    if (m1_regime == MarketRegime.BULLISH) != (bias == Direction.BULLISH):
        return None  # entry-timeframe conflict with HTF bias

    sweep = latest_sweep(m15, within=max_sweep_age_bars)
    if sweep is None:
        return None
    expected = Direction.BEARISH if sweep.side == "buy_side" else Direction.BULLISH
    if expected != bias:
        return None  # sweep must align with HTF bias

    brk = latest_break(m15, within=max_break_age_bars, direction=bias, kind="CHoCH") \
        or latest_break(m15, within=max_break_age_bars, direction=bias, kind="MSS")
    if brk is None or brk.index < sweep.index:
        return None  # structure must break AFTER the sweep

    fvg = latest_fvg(m15, direction=bias, displacement_only=True, within=max_break_age_bars)
    if fvg is None or not (brk.index - 1 <= fvg.index <= brk.index + 3):
        return None  # displacement FVG around the break

    blocks = find_order_blocks(m15, [brk])
    ob = ob_for_break(blocks, brk.index, bias)
    if ob is None:
        return None

    entry = (fvg.top + fvg.bottom) / 2 if entry_at_fvg_mid else ob.top
    stop = min(fvg.bottom, ob.bottom) - (0.1 * (fvg.top - fvg.bottom)) \
        if bias == Direction.BULLISH \
        else max(fvg.top, ob.top) + (0.1 * (fvg.top - fvg.bottom))
    invalidation = fvg.bottom if bias == Direction.BULLISH else fvg.top

    swing_high = max(c.high for c in m15[brk.index:])
    swing_low = min(c.low for c in m15[brk.index:])
    target = swing_high if bias == Direction.BULLISH else swing_low
    risk = abs(entry - stop)
    reward = abs(target - entry)
    if risk <= 0 or reward / risk < min_rr:
        return None

    return TradeSetup(
        symbol=symbol, direction=bias, bias=bias, bias_timeframe="H4",
        entry_timeframe=entry_timeframe, sweep=sweep, structure_break=brk,
        fvg=fvg, order_block=ob, entry=entry, stop_loss=stop,
        take_profit=target, risk_reward=reward / risk,
        invalidation_level=invalidation)


def validate_setup(
    setup: TradeSetup,
    min_rr: float = 3.0,
    require_live_data: bool = True,
    data_is_live: bool = False,
    spread_ok: bool = True,
    risk_checks_pass: bool = True,
) -> ValidationReport:
    """Deterministic gate. All four SMC conditions + bias + RR + risk."""
    passed, failed, warnings = [], [], []

    def check(cond: bool, name: str):
        (passed if cond else failed).append(name)

    check(setup.sweep is not None, "liquidity_sweep")
    check(setup.structure_break is not None and setup.structure_break.body_close,
          "mss_choch_body_close")
    check(setup.fvg is not None and setup.fvg.displacement, "displacement_fvg")
    check(setup.order_block is not None and not setup.order_block.mitigated,
          "order_block_valid")
    check(setup.direction == setup.bias, "htf_bias_alignment")
    check(setup.risk_reward >= min_rr, f"min_rr_{min_rr}")
    if require_live_data:
        check(data_is_live, "live_data_fresh")
    check(spread_ok, "spread_within_limits")
    check(risk_checks_pass, "risk_checks_pass")

    eligible = not failed
    if setup.risk_reward < min_rr:
        warnings.append(
            f"RR {setup.risk_reward:.2f} below minimum {min_rr}")
    return ValidationReport(
        eligible=eligible, passed=passed, failed=failed, warnings=warnings,
        engine_state="ELIGIBLE" if eligible else "STANDBY")
