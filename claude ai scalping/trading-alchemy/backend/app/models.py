"""Domain models shared by the SMC engine, risk engine, basket logic and execution."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Tuple


class Direction(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class Bias(str, Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    RANGING = "RANGING"
    CHOPPY = "CHOPPY"


class DecisionStatus(str, Enum):
    ELIGIBLE = "ELIGIBLE"
    STANDBY = "STANDBY"


@dataclass(frozen=True)
class Candle:
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0

    @property
    def body(self) -> float:
        return abs(self.close - self.open)

    @property
    def bullish(self) -> bool:
        return self.close > self.open

    @property
    def bearish(self) -> bool:
        return self.close < self.open


@dataclass(frozen=True)
class Swing:
    index: int          # candle that forms the swing
    confirmed_at: int   # first candle index at which the swing is known (no look-ahead)
    price: float
    is_high: bool


@dataclass(frozen=True)
class Sweep:
    index: int          # candle that swept liquidity
    swept: Swing        # the swing low that was taken out and reclaimed
    depth_atr: float    # how far below the swept level the wick went, in ATR units


@dataclass(frozen=True)
class FVG:
    index: int          # displacement (middle) candle
    low: float
    high: float


@dataclass(frozen=True)
class OrderBlock:
    index: int
    low: float
    high: float


@dataclass(frozen=True)
class Setup:
    symbol: str
    direction: Direction
    entry: float
    stop: float
    target: float
    rr: float
    order_block: Tuple[float, float]
    fvg: Tuple[float, float]
    formed_at: datetime
    key: str            # idempotency key: identical setups map to the same key


@dataclass(frozen=True)
class Decision:
    status: DecisionStatus
    direction: Direction
    reasons: Tuple[str, ...]
    bias: Bias
    setup: Optional[Setup] = None
    evidence: dict = field(default_factory=dict)


@dataclass(frozen=True)
class PnlItem:
    """One P/L component. Open-position items and closed-deal items must never overlap."""
    profit: float = 0.0
    swap: float = 0.0
    commission: float = 0.0
    fee: float = 0.0

    @property
    def total(self) -> float:
        return self.profit + self.swap + self.commission + self.fee
