"""Data utilities: load MT5-exported history, resample timeframes, and generate synthetic
series for smoke tests. Synthetic data is NOT market data and must never be used to
judge the strategy."""
from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from typing import Dict, List

from .models import Candle

_TIME_FORMATS = ("%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M", "%Y-%m-%d %H:%M:%S",
                 "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S")
_EPOCH = datetime(1970, 1, 1)


def _parse_time(text: str) -> datetime:
    for fmt in _TIME_FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt)
        except ValueError:
            pass
    raise ValueError(f"unrecognised timestamp: {text!r}")


def load_csv(path: str) -> List[Candle]:
    """Load OHLCV history. Accepts MT5 exports (tab-separated, <DATE> <TIME> <OPEN> ... headers)
    and plain CSV with a single time column. Validates OHLC and strict time ordering."""
    with open(path, newline="") as fh:
        header = fh.readline()
        delimiter = "\t" if "\t" in header else ","
        fh.seek(0)
        out: List[Candle] = []
        for raw in csv.DictReader(fh, delimiter=delimiter):
            row = {k.strip().strip("<>").lower(): (v or "").strip()
                   for k, v in raw.items() if k}
            ts = f"{row['date']} {row['time']}" if "date" in row and "time" in row else row["time"]
            volume = float(row.get("vol") or row.get("volume") or row.get("tickvol") or 0.0)
            c = Candle(_parse_time(ts), float(row["open"]), float(row["high"]),
                       float(row["low"]), float(row["close"]), volume)
            if c.high < c.low or c.high < max(c.open, c.close) or c.low > min(c.open, c.close):
                raise ValueError(f"inconsistent OHLC at {c.time}")
            out.append(c)
    for a, b in zip(out, out[1:]):
        if b.time <= a.time:
            raise ValueError(f"timestamps not strictly increasing at {b.time}")
    return out


def resample_time(candles: List[Candle], minutes: int) -> List[Candle]:
    """Aggregate to clock-aligned buckets (e.g. 240 for H4). Gap-safe: buckets follow the
    clock, not the count of bars, so weekends and missing bars do not shift alignment."""
    groups: Dict[datetime, List[Candle]] = {}
    for c in candles:
        mins = int((c.time - _EPOCH).total_seconds() // 60)
        key = _EPOCH + timedelta(minutes=mins - mins % minutes)
        groups.setdefault(key, []).append(c)
    out = []
    for key, g in groups.items():
        out.append(Candle(key, g[0].open, max(c.high for c in g), min(c.low for c in g),
                          g[-1].close, sum(c.volume for c in g)))
    return out


def synthetic_series(n: int, seed: int = 0, start: datetime = datetime(2025, 1, 6),
                     minutes: int = 15, start_price: float = 2000.0,
                     sigma: float = 0.0015) -> List[Candle]:
    """SYNTHETIC random walk for smoke tests only. Not market data."""
    rng = random.Random(seed)
    out = []
    price = start_price
    t = start
    for _ in range(n):
        o = price
        c = o * (1 + rng.gauss(0, sigma))
        hi = max(o, c) * (1 + abs(rng.gauss(0, sigma / 2)))
        lo = min(o, c) * (1 - abs(rng.gauss(0, sigma / 2)))
        out.append(Candle(t, o, hi, lo, c, float(rng.randint(100, 1000))))
        price = c
        t += timedelta(minutes=minutes)
    return out
