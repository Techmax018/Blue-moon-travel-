"""Market-structure detection: MSS / CHoCH with mandatory candle-BODY close.

CHoCH  = first structural break AGAINST the prevailing swing direction.
MSS    = subsequent break in the direction of the new structure.
Both require a candle-body close beyond the broken swing level. A
wick-only poke is explicitly rejected.
"""
from __future__ import annotations

from typing import List, Optional

from .models import Candle, Direction, StructureBreak
from .liquidity import find_swing_points


def _last_unbroken_swings(candles: List[Candle], upto: int, lookback: int):
    """Most recent swing high and swing low that existed at index `upto`."""
    swings = [s for s in find_swing_points(candles, lookback) if s.index < upto]
    swing_high = next((s for s in reversed(swings) if s.kind == "high"), None)
    swing_low = next((s for s in reversed(swings) if s.kind == "low"), None)
    return swing_high, swing_low


def detect_structure_breaks(
    candles: List[Candle],
    lookback: int = 5,
    min_body_close_margin: float = 0.0,
) -> List[StructureBreak]:
    if len(candles) < lookback * 2 + 2:
        return []

    breaks: List[StructureBreak] = []
    # prevailing trend starts unknown; None until first CHoCH
    trend: Optional[Direction] = None

    for i in range(lookback + 1, len(candles)):
        c = candles[i]
        swing_high, swing_low = _last_unbroken_swings(candles, i, lookback)

        bull_break = None
        bear_break = None
        if swing_high is not None and c.close > swing_high.price + min_body_close_margin:
            # body close = the close itself is beyond the level (open may be either side)
            body_beyond = min(c.open, c.close) <= swing_high.price and c.close > swing_high.price
            if body_beyond:
                bull_break = swing_high
        if swing_low is not None and c.close < swing_low.price - min_body_close_margin:
            body_beyond = max(c.open, c.close) >= swing_low.price and c.close < swing_low.price
            if body_beyond:
                bear_break = swing_low

        if bull_break is not None:
            kind = "CHoCH" if trend != Direction.BULLISH else "MSS"
            breaks.append(StructureBreak(
                index=i, direction=Direction.BULLISH, broke_level=bull_break.price,
                close_price=c.close, kind=kind, body_close=True))
            trend = Direction.BULLISH
        elif bear_break is not None:
            kind = "CHoCH" if trend != Direction.BEARISH else "MSS"
            breaks.append(StructureBreak(
                index=i, direction=Direction.BEARISH, broke_level=bear_break.price,
                close_price=c.close, kind=kind, body_close=True))
            trend = Direction.BEARISH
    return breaks


def latest_break(
    candles: List[Candle],
    within: int = 20,
    direction: Optional[Direction] = None,
    kind: Optional[str] = None,
    lookback: int = 5,
) -> Optional[StructureBreak]:
    brks = detect_structure_breaks(candles, lookback=lookback)
    brks = [b for b in brks if b.index >= len(candles) - 1 - within]
    if direction is not None:
        brks = [b for b in brks if b.direction == direction]
    if kind is not None:
        brks = [b for b in brks if b.kind == kind]
    return brks[-1] if brks else None
