"""Fair Value Gap (FVG) detection with a displacement test.

Bullish FVG: low of candle[i] > high of candle[i-2] (gap between bar 1 and 3).
Bearish FVG: high of candle[i] < low of candle[i-2].
The gap is only flagged `displacement=True` when the three-candle impulse
covers at least `displacement_atr_mult` x ATR and the middle candle body
dominates the impulse range. A gap without displacement is NOT eligible
under the strategy's rule-based validation.
"""
from __future__ import annotations

from typing import List

from .models import Candle, Direction, FairValueGap


def atr(candles: List[Candle], period: int = 14) -> float:
    trs = []
    for prev, cur in zip(candles[:-1], candles[1:]):
        trs.append(max(
            cur.high - cur.low,
            abs(cur.high - prev.close),
            abs(cur.low - prev.close),
        ))
    window = trs[-period:]
    return sum(window) / len(window) if window else 0.0


def detect_fvgs(
    candles: List[Candle],
    displacement_atr_mult: float = 1.5,
    min_body_ratio: float = 0.35,
    atr_period: int = 14,
) -> List[FairValueGap]:
    gaps: List[FairValueGap] = []
    for i in range(2, len(candles)):
        c1, c2, c3 = candles[i - 2], candles[i - 1], candles[i]

        if c3.low > c1.high:  # bullish gap
            direction = Direction.BULLISH
            top, bottom = c3.low, c1.high
        elif c3.high < c1.low:  # bearish gap
            direction = Direction.BEARISH
            top, bottom = c1.low, c3.high
        else:
            continue

        impulse = max(c1.high, c2.high, c3.high) - min(c1.low, c2.low, c3.low)
        a = atr(candles[: i + 1], atr_period)
        disp = a > 0 and impulse >= displacement_atr_mult * a and c2.body >= min_body_ratio * impulse
        gaps.append(FairValueGap(
            index=i - 1, top=top, bottom=bottom,
            direction=direction, displacement=disp))
    return gaps


def latest_fvg(
    candles: List[Candle],
    direction: Direction | None = None,
    displacement_only: bool = True,
    within: int = 20,
    **kwargs,
) -> FairValueGap | None:
    gaps = detect_fvgs(candles, **kwargs)
    gaps = [g for g in gaps if g.index >= len(candles) - 1 - within]
    if direction is not None:
        gaps = [g for g in gaps if g.direction == direction]
    if displacement_only:
        gaps = [g for g in gaps if g.displacement]
    return gaps[-1] if gaps else None


def is_mitigated(gap: FairValueGap, candles_after: List[Candle]) -> bool:
    """A gap is mitigated once price fully trades back through it."""
    for c in candles_after:
        if gap.direction == Direction.BULLISH and c.low <= gap.bottom:
            return True
        if gap.direction == Direction.BEARISH and c.high >= gap.top:
            return True
    return False
