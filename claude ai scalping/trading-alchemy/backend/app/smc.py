"""Smart Money Concepts detection.

All structure detection runs in "bullish space". For SHORT setups the candles are
mirrored (prices negated, highs and lows swapped) so one implementation serves both
sides. Levels are mapped back to real prices with `price_from_space` / `zone_from_space`.

Swings are only reported once confirmed (n candles to the right), so detection never
uses future data.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from .models import FVG, Bias, Candle, Direction, OrderBlock, Sweep, Swing


def _sign(direction: Direction) -> float:
    return 1.0 if direction == Direction.LONG else -1.0


def to_space(candles: List[Candle], direction: Direction) -> List[Candle]:
    if direction == Direction.LONG:
        return list(candles)
    return [Candle(c.time, -c.open, -c.low, -c.high, -c.close, c.volume) for c in candles]


def price_from_space(price: float, direction: Direction) -> float:
    return _sign(direction) * price


def zone_from_space(low: float, high: float, direction: Direction) -> Tuple[float, float]:
    a = price_from_space(low, direction)
    b = price_from_space(high, direction)
    return (min(a, b), max(a, b))


def atr(candles: List[Candle], period: int = 14) -> float:
    """Simple average true range. Mirror-invariant, so it works in either space."""
    if len(candles) < 2:
        return 0.0
    trs = []
    for prev, cur in zip(candles, candles[1:]):
        trs.append(max(cur.high - cur.low,
                       abs(cur.high - prev.close),
                       abs(cur.low - prev.close)))
    window = trs[-period:]
    return sum(window) / len(window)


def find_swings(candles: List[Candle], n: int = 2) -> List[Swing]:
    """Fractal swings: a high (low) strictly above (below) n candles on the left and
    not below (above) n candles on the right. Each swing records when it was confirmed."""
    out: List[Swing] = []
    for i in range(n, len(candles) - n):
        c = candles[i]
        left = candles[i - n:i]
        right = candles[i + 1:i + n + 1]
        if all(c.high > x.high for x in left) and all(c.high >= x.high for x in right):
            out.append(Swing(i, i + n, c.high, True))
        if all(c.low < x.low for x in left) and all(c.low <= x.low for x in right):
            out.append(Swing(i, i + n, c.low, False))
    return out


def latest_sweep(candles: List[Candle], swings: List[Swing],
                 lookback: int = 50, atr_val: float = 0.0) -> Optional[Sweep]:
    """Most recent candle that wicks below a confirmed swing low and closes back above it."""
    lows = [s for s in swings if not s.is_high]
    n = len(candles)
    for idx in range(n - 1, max(-1, n - 1 - lookback), -1):
        c = candles[idx]
        swept = [L for L in lows if L.confirmed_at < idx and c.low < L.price < c.close]
        if swept:
            L = max(swept, key=lambda s: s.index)
            depth = (L.price - c.low) / atr_val if atr_val > 0 else 0.0
            return Sweep(idx, L, depth)
    return None


def find_mss(candles: List[Candle], swings: List[Swing], sweep: Sweep
             ) -> Optional[Tuple[Swing, int]]:
    """Market structure shift: first candle after the sweep whose BODY closes above the
    last swing high confirmed before the sweep. Returns (broken_high, mss_index)."""
    highs = [s for s in swings if s.is_high and s.confirmed_at < sweep.index]
    if not highs:
        return None
    broken = max(highs, key=lambda s: s.index)
    for i in range(sweep.index + 1, len(candles)):
        if candles[i].close > broken.price:
            return broken, i
    return None


def find_displacement_fvg(candles: List[Candle], sweep_idx: int, mss_idx: int,
                          mult: float, atr_period: int = 14) -> Optional[FVG]:
    """Bullish fair value gap created by a strong bullish displacement candle.
    The displacement body must be >= mult * ATR measured AT that candle (no look-ahead).
    The gap is candles[b-1].high up to candles[b+1].low, with no overlap."""
    last_b = min(mss_idx, len(candles) - 2)
    for b in range(sweep_idx + 1, last_b + 1):
        prev_c, mid, next_c = candles[b - 1], candles[b], candles[b + 1]
        if not mid.bullish or mid.body < mult * atr(candles[:b + 1], atr_period):
            continue
        if prev_c.high < next_c.low:
            return FVG(b, prev_c.high, next_c.low)
    return None


def find_order_block(candles: List[Candle], sweep_idx: int, disp_idx: int
                     ) -> Optional[OrderBlock]:
    """Last bearish candle between the sweep and the displacement: the origin of the up-move."""
    for j in range(disp_idx - 1, sweep_idx - 1, -1):
        if candles[j].bearish:
            return OrderBlock(j, candles[j].low, candles[j].high)
    return None


def classify_bias(candles: List[Candle], n: int = 3) -> Bias:
    """Structure bias from the last two confirmed swing highs and lows."""
    swings = find_swings(candles, n)
    highs = [s for s in swings if s.is_high]
    lows = [s for s in swings if not s.is_high]
    if len(highs) < 2 or len(lows) < 2:
        return Bias.CHOPPY
    hh = highs[-1].price > highs[-2].price
    hl = lows[-1].price > lows[-2].price
    lh = highs[-1].price < highs[-2].price
    ll = lows[-1].price < lows[-2].price
    if hh and hl:
        return Bias.BULLISH
    if lh and ll:
        return Bias.BEARISH
    return Bias.RANGING
