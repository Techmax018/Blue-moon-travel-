"""Liquidity sweep detection.

A sweep is a stop-run: price pokes beyond a prior swing high/low but
the candle closes back on the inside of that level. Wick-only
penetration with an inside close is the classic Smart-Money sweep.
"""
from __future__ import annotations

from typing import List

from .models import Candle, LiquiditySweep, SwingPoint


def find_swing_points(candles: List[Candle], lookback: int = 5) -> List[SwingPoint]:
    """Pivot highs/lows with `lookback` bars on each side."""
    swings: List[SwingPoint] = []
    n = len(candles)
    for i in range(lookback, n - lookback):
        window = candles[i - lookback: i + lookback + 1]
        c = candles[i]
        if c.high == max(k.high for k in window):
            swings.append(SwingPoint(index=i, price=c.high, kind="high"))
        if c.low == min(k.low for k in window):
            swings.append(SwingPoint(index=i, price=c.low, kind="low"))
    return swings


def detect_sweeps(
    candles: List[Candle],
    lookback: int = 5,
    min_wick_beyond: float = 0.0,
) -> List[LiquiditySweep]:
    """Detect liquidity sweeps against swing points formed before the
    sweeping candle. A candle must close back inside the level to count."""
    if len(candles) < lookback * 2 + 2:
        return []

    swings = find_swing_points(candles, lookback)
    sweeps: List[LiquiditySweep] = []
    seen_levels = set()

    for i in range(1, len(candles)):
        c = candles[i]
        # candidate swings strictly before the sweeping candle
        prior = [s for s in swings if s.index < i]
        for s in prior:
            key = (s.kind, round(s.price, 10))
            if key in seen_levels:
                continue
            if s.kind == "high" and c.high > s.price + min_wick_beyond and c.close < s.price:
                sweeps.append(LiquiditySweep(
                    index=i, level=s.price, side="buy_side",
                    sweep_wick=c.high - s.price, swing_index=s.index,
                ))
                seen_levels.add(key)
            elif s.kind == "low" and c.low < s.price - min_wick_beyond and c.close > s.price:
                sweeps.append(LiquiditySweep(
                    index=i, level=s.price, side="sell_side",
                    sweep_wick=s.price - c.low, swing_index=s.index,
                ))
                seen_levels.add(key)
    return sweeps


def latest_sweep(
    candles: List[Candle], within: int = 20, lookback: int = 5
) -> LiquiditySweep | None:
    sweeps = detect_sweeps(candles, lookback=lookback)
    recent = [s for s in sweeps if s.index >= len(candles) - 1 - within]
    return recent[-1] if recent else None
