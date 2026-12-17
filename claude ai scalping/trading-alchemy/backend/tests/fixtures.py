"""Deterministic candle fixtures. The LTF scenario is hand-built so every SMC step is
verifiable by hand (see comments). The SHORT scenario is the exact price mirror of it."""
from datetime import datetime, timedelta

from app.models import Candle
from app.risk import InstrumentSpec

T0 = datetime(2026, 1, 5, 9, 0)

# (open, high, low, close) for the LTF bullish scenario, indices 0..17
LTF_RAW = [
    (100.0, 101.0, 99.0, 100.5),    # 0
    (100.5, 102.0, 100.0, 101.5),   # 1
    (101.5, 103.0, 101.0, 102.5),   # 2  swing high 103 (broken-structure level)
    (102.5, 102.8, 101.5, 101.8),   # 3
    (101.8, 102.0, 100.0, 100.2),   # 4  swing low 100 (liquidity)
    (100.2, 101.0, 100.1, 100.8),   # 5
    (100.8, 101.5, 100.4, 101.2),   # 6
    (101.2, 102.5, 101.0, 102.0),   # 7
    (102.0, 102.2, 101.2, 101.4),   # 8
    (101.4, 101.6, 99.5, 100.8),    # 9  SWEEP: wick to 99.5, closes back above 100
    (100.9, 101.0, 100.5, 100.6),   # 10 bearish order block [100.5, 101.0]
    (101.2, 104.6, 101.1, 104.6),   # 11 displacement, closes above 103 (MSS); FVG 101.0..102.5
    (104.2, 105.0, 102.5, 104.8),   # 12 confirms the gap
    (104.8, 106.0, 104.5, 105.5),   # 13
    (105.5, 107.0, 105.2, 106.5),   # 14
    (106.5, 111.0, 106.4, 110.5),   # 15 swing high 111 = external liquidity target
    (110.5, 110.8, 108.5, 109.0),   # 16
    (109.0, 109.5, 108.0, 108.5),   # 17
]


def _candles(raw, start=T0, minutes=15):
    out = []
    for i, (o, h, l, c) in enumerate(raw):
        out.append(Candle(start + timedelta(minutes=minutes * i), o, h, l, c))
    return out


def ltf_long():
    return _candles(LTF_RAW)


def ltf_short():
    """Exact price mirror around 200: highs and lows swap."""
    return _candles([(200 - o, 200 - l, 200 - h, 200 - c) for (o, h, l, c) in LTF_RAW])


def htf_uptrend(cycles=6):
    """Zig-zag with rising peaks and troughs: classify_bias -> BULLISH."""
    closes = []
    for k in range(cycles):
        base = 100 + 2 * k
        closes += [base, base + 1, base + 2, base + 3, base + 4, base + 3, base + 2, base + 1]
    raw = []
    prev = closes[0]
    for v in closes:
        o = prev
        raw.append((o, max(o, v) + 0.3, min(o, v) - 0.3, v))
        prev = v
    return _candles(raw, minutes=240)


def htf_downtrend(cycles=6):
    return _candles([(200 - o, 200 - l, 200 - h, 200 - c)
                     for (o, h, l, c) in [(r.open, r.high, r.low, r.close) for r in htf_uptrend(cycles)]],
                    minutes=240)


def gold_spec():
    # XAUUSD-like: 0.01 price tick worth 1.0 account unit per 1.0 lot
    return InstrumentSpec("XAUUSD", tick_size=0.01, tick_value=1.0,
                          volume_min=0.01, volume_max=100.0, volume_step=0.01)
