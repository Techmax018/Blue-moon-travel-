"""Shared candle fixtures for SMC tests.

Designed for pivot lookback=3: each swept swing is confirmed by the
three bars on each side BEFORE the sweep candle (the sweep candle pokes
beyond the level, so it sits outside the pivot window by >=1 bar).
"""
from datetime import datetime, timedelta, timezone

from app.core.smc.models import Candle


def mk(candles, step_ts=900):
    ts0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    out = []
    for i, (o, h, l, c) in enumerate(candles):
        out.append(Candle(ts=ts0 + timedelta(seconds=step_ts * i),
                          open=o, high=h, low=l, close=c))
    return out


def downtrend_then_sweep_choch():
    """Downtrend -> sell-side sweep of the swing low 101.0 (bar 6)
    -> bullish displacement -> CHoCH body close above 103.9 (bar 12)
    -> bullish displacement FVG between bar 10 high and bar 12 low."""
    return mk([
        # 0-2: decline (highs stay below the bar-3 swing high 103.9)
        (103.5, 103.7, 102.9, 103.2),
        (103.2, 103.4, 102.4, 102.6),
        (102.6, 102.8, 101.8, 102.0),
        # 3: swing high 103.9 (pivot: bars 0-2 lower highs, 4-6 lower highs)
        (102.2, 103.9, 102.0, 102.4),
        # 4-5: decline toward the low
        (102.4, 103.2, 102.1, 102.5),
        (102.5, 103.0, 101.8, 102.0),
        # 6: swing low 101.0 (pivot: bars 3-5 higher lows, 7-9 higher lows)
        (102.0, 102.2, 101.0, 101.3),
        # 7-9: base above the low (keeps bar 6 a valid pivot)
        (101.3, 101.5, 101.2, 101.4),
        (101.4, 101.6, 101.1, 101.5),
        (101.5, 101.7, 101.2, 101.6),
        # 10: SWEEP — pokes 100.4 below 101.0, closes back above at 101.7
        (101.6, 101.9, 100.4, 101.7),
        # 11-12: bullish displacement, CHoCH body close above 103.9
        (101.7, 103.4, 101.5, 103.2),
        (103.2, 104.6, 102.8, 104.4),
        # 13: continuation
        (104.4, 104.8, 104.2, 104.6),
    ])


def uptrend_then_sweep_choch():
    """Uptrend -> buy-side sweep of the swing high 105.4 (bar 8)
    -> bearish displacement -> CHoCH body close below 101.0 (bar 14)
    -> bearish displacement FVG between bar 12 low and bar 14 high."""
    return mk([
        # 0-2: base above the swing low
        (102.0, 102.4, 101.6, 102.0),
        (102.0, 102.2, 101.2, 101.6),
        (101.6, 101.9, 101.1, 101.4),
        # 3: swing low 101.0 (pivot: bars 0-2 higher lows, 4-6 higher lows)
        (101.4, 102.0, 101.0, 101.8),
        # 4-7: uptrend
        (101.8, 102.6, 101.5, 102.4),
        (102.4, 103.4, 102.2, 103.2),
        (103.2, 104.4, 103.0, 104.2),
        (104.2, 105.2, 104.0, 105.0),
        # 8: swing high 105.4 (pivot: bars 5-7 lower highs, 9-11 lower highs)
        (105.0, 105.4, 104.8, 105.2),
        # 9-11: pullback below the high (keeps bar 8 a valid pivot)
        (105.2, 104.9, 104.2, 104.4),
        (104.4, 104.6, 103.8, 104.0),
        (104.0, 104.2, 103.6, 103.8),
        # 12: SWEEP — pokes 106.0 above 105.4, closes back below at 104.2
        (103.8, 106.0, 103.6, 104.2),
        # 13-14: bearish displacement, CHoCH body close below 101.0
        (104.2, 104.4, 101.8, 102.0),
        (102.0, 102.2, 99.6, 99.8),
    ])


def flat():
    return mk([(100.0, 100.4, 99.6, 100.0)] * 30)
