"""Core domain models for the Trading Alchemy Engine.

Pure dataclasses shared by SMC detectors, the risk engine, the AI
annotation service and the execution layer. No I/O and no MT5 imports
here: everything must be unit-testable on plain candle data.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Direction(str, enum.Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"


class MarketRegime(str, enum.Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    RANGING = "ranging"
    CHOPPY = "choppy"


@dataclass(frozen=True)
class Candle:
    ts: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0

    @property
    def body(self) -> float:
        return abs(self.close - self.open)

    @property
    def range(self) -> float:
        return self.high - self.low

    @property
    def is_bullish(self) -> bool:
        return self.close > self.open

    @property
    def upper_wick(self) -> float:
        return self.high - max(self.open, self.close)

    @property
    def lower_wick(self) -> float:
        return min(self.open, self.close) - self.low


@dataclass(frozen=True)
class SwingPoint:
    index: int
    price: float
    kind: str  # "high" | "low"


@dataclass
class LiquiditySweep:
    """A stop-run through a swing level that closes back inside it.

    side="buy_side"  -> highs swept (sell-side liquidity above taken)
    side="sell_side" -> lows swept (buy-side liquidity below taken)
    """
    index: int            # candle that swept the level
    level: float          # swept swing price
    side: str
    sweep_wick: float     # how far beyond the level price poked
    swing_index: int      # index of the original swing point


@dataclass
class StructureBreak:
    index: int
    direction: Direction
    broke_level: float
    close_price: float
    kind: str             # "CHoCH" (first break against prior trend) | "MSS"
    body_close: bool      # close beyond level by candle BODY (never wick-only)


@dataclass
class FairValueGap:
    index: int            # index of the middle (displacement) candle
    top: float
    bottom: float
    direction: Direction
    displacement: bool    # created by a displacement leg (body/ATR test)


@dataclass
class OrderBlock:
    index: int            # index of the opposing candle before displacement
    top: float
    bottom: float
    direction: Direction  # direction of the expected move FROM the block
    mitigated: bool = False


@dataclass
class TradeSetup:
    """A fully described SMC setup candidate (not yet an order)."""
    symbol: str
    direction: Direction
    bias: Direction
    bias_timeframe: str
    entry_timeframe: str
    sweep: LiquiditySweep
    structure_break: StructureBreak
    fvg: FairValueGap
    order_block: OrderBlock
    entry: float
    stop_loss: float
    take_profit: float
    risk_reward: float
    invalidation_level: float
    rationale: str = ""
    confidence: float = 0.0     # 0..1 evidence-weighted score, NOT a profit probability
    confidence_reasons: list = field(default_factory=list)
    status: str = "pending_validation"  # pending_validation | eligible | rejected | standby


@dataclass
class ValidationReport:
    eligible: bool
    passed: list = field(default_factory=list)
    failed: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    engine_state: str = "STANDBY"  # ELIGIBLE only when every condition passes


# ---------------------------------------------------------------- position side

@dataclass
class Position:
    ticket: int
    symbol: str
    direction: Direction
    volume: float
    entry_price: float
    current_price: float
    profit: float          # floating P/L from broker (quote currency)
    swap: float = 0.0
    commission: float = 0.0
    magic: int = 0
    comment: str = ""
    sl: Optional[float] = None
    tp: Optional[float] = None


@dataclass
class PendingOrder:
    ticket: int
    symbol: str
    direction: Direction
    volume: float
    order_type: str        # "buy_limit" | "sell_limit"
    price: float
    sl: Optional[float] = None
    tp: Optional[float] = None
    magic: int = 0
    comment: str = ""


@dataclass
class AccountState:
    balance: float
    equity: float
    currency: str = "USD"
    positions: list = field(default_factory=list)      # list[Position]
    pending_orders: list = field(default_factory=list)  # list[PendingOrder]
    realized_pnl_today: float = 0.0                     # incl. commission/swap
    connection_alive: bool = True
    last_tick_age_seconds: Optional[float] = None       # data freshness


@dataclass
class BasketState:
    """Aggregated basket metrics. Never double-counts: per-position
    commission/swap is counted once; closed-deal commissions are only
    merged in when the open-position estimate is not already present."""
    realized_pnl: float = 0.0
    open_profit: float = 0.0
    open_swap: float = 0.0
    open_commission: float = 0.0
    open_fees: float = 0.0
    liquidating: bool = False

    @property
    def net_pnl(self) -> float:
        return (
            self.realized_pnl
            + self.open_profit
            + self.open_swap
            + self.open_commission
            + self.open_fees
        )