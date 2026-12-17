"""Deterministic SMC strategy. The AI layer may explain a decision but never overrides it.

A setup is ELIGIBLE only when ALL of these hold:
  1. Higher-timeframe structure is bullish (for LONG; mirrored for SHORT).
  2. A valid liquidity sweep of a confirmed swing low.
  3. A confirmed MSS: a candle BODY closes above the last swing high before the sweep.
  4. A displacement candle that creates a fair value gap.
  5. A valid order block between the sweep and the displacement.
  6. A target beyond the broken high, with RR >= min_rr.
Any failure returns STANDBY with the first failing reason.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from typing import List

from .models import Bias, Candle, Decision, DecisionStatus, Direction, Setup
from .smc import (atr, classify_bias, find_displacement_fvg, find_mss, find_order_block,
                  find_swings, latest_sweep, price_from_space, to_space, zone_from_space)


@dataclass(frozen=True)
class StrategyConfig:
    min_rr: float = 3.0
    ltf_swing_n: int = 2
    htf_swing_n: int = 3
    sweep_lookback: int = 50
    displacement_atr_mult: float = 1.5
    atr_period: int = 14
    stop_buffer_atr: float = 0.1
    min_ltf_candles: int = 15
    min_htf_candles: int = 30


def _standby(direction: Direction, reason: str, bias: Bias) -> Decision:
    return Decision(DecisionStatus.STANDBY, direction, (reason,), bias)


def _setup_key(symbol: str, direction: Direction, formed_at: datetime,
               fvg_index: int, entry: float) -> str:
    raw = "|".join([symbol, direction.value, formed_at.isoformat(),
                    str(fvg_index), f"{entry:.8f}"])
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def evaluate(symbol: str, direction: Direction, htf: List[Candle], ltf: List[Candle],
             cfg: StrategyConfig = StrategyConfig()) -> Decision:
    if len(htf) < cfg.min_htf_candles or len(ltf) < cfg.min_ltf_candles:
        return _standby(direction, "insufficient candle history", Bias.CHOPPY)

    htf_s = to_space(htf, direction)
    bias = classify_bias(htf_s, cfg.htf_swing_n)
    if bias != Bias.BULLISH:
        return _standby(direction, f"HTF bias {bias.value} not aligned with {direction.value}", bias)

    ltf_s = to_space(ltf, direction)
    a = atr(ltf_s, cfg.atr_period)
    if a <= 0:
        return _standby(direction, "ATR unavailable", bias)

    swings = find_swings(ltf_s, cfg.ltf_swing_n)

    sweep = latest_sweep(ltf_s, swings, cfg.sweep_lookback, a)
    if sweep is None:
        return _standby(direction, "no valid liquidity sweep in lookback", bias)

    mss = find_mss(ltf_s, swings, sweep)
    if mss is None:
        return _standby(direction, "no MSS: no candle body close above structure after sweep", bias)
    broken_high, mss_idx = mss

    fvg = find_displacement_fvg(ltf_s, sweep.index, mss_idx, cfg.displacement_atr_mult,
                                 cfg.atr_period)
    if fvg is None:
        return _standby(direction, "no displacement-created fair value gap", bias)

    ob = find_order_block(ltf_s, sweep.index, fvg.index)
    if ob is None:
        return _standby(direction, "no order block between sweep and displacement", bias)

    entry_m = (ob.low + ob.high) / 2.0
    stop_m = min(ltf_s[sweep.index].low, ob.low) - cfg.stop_buffer_atr * a
    risk_m = entry_m - stop_m
    if risk_m <= 0:
        return _standby(direction, "invalid risk geometry", bias)

    # A pending limit must not already have been traded through.
    if any(c.low <= entry_m for c in ltf_s[ob.index + 1:]):
        return _standby(direction, "entry zone already traded; limit would be filled or missed", bias)

    floor = max(entry_m, broken_high.price)
    targets = [s.price for s in swings if s.is_high and s.price > floor]
    if not targets:
        return _standby(direction, "no external liquidity target beyond broken high", bias)
    target_m = min(targets)

    rr = (target_m - entry_m) / risk_m
    if rr < cfg.min_rr:
        return _standby(direction, f"RR {rr:.2f} below minimum {cfg.min_rr:.2f}", bias)

    entry = price_from_space(entry_m, direction)
    stop = price_from_space(stop_m, direction)
    target = price_from_space(target_m, direction)
    formed_at = ltf[ob.index].time

    setup = Setup(
        symbol=symbol,
        direction=direction,
        entry=entry,
        stop=stop,
        target=target,
        rr=round(rr, 4),
        order_block=zone_from_space(ob.low, ob.high, direction),
        fvg=zone_from_space(fvg.low, fvg.high, direction),
        formed_at=formed_at,
        key=_setup_key(symbol, direction, formed_at, fvg.index, entry),
    )

    disp_ratio = ltf_s[fvg.index].body / a
    # Evidence score: a transparent heuristic for ranking, NOT a probability of profit.
    score = 40 + 20 * min(sweep.depth_atr, 1.0) + 20 * min(disp_ratio / 3.0, 1.0) + 20 * min(rr / 5.0, 1.0)
    evidence = {
        "htf_bias": bias.value,
        "sweep_depth_atr": round(sweep.depth_atr, 3),
        "displacement_body_atr": round(disp_ratio, 3),
        "rr": round(rr, 3),
        "evidence_score": round(score),
        "score_note": "heuristic evidence score, not a probability of profit",
    }
    return Decision(DecisionStatus.ELIGIBLE, direction, (), bias, setup, evidence)
