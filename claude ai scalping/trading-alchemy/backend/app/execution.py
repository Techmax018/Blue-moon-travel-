"""Execution layer: broker protocol, paper broker, idempotent order gateway, audit log.

Only the ExecutionGateway places orders, and only after the risk engine approves them.
The paper broker simulates limit fills and P/L for demo and tests. A real MT5 adapter
must implement the same Broker protocol and is not included in this pass.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Dict, List, Optional, Protocol

from .models import Decision, Direction, PnlItem
from .risk import InstrumentSpec


@dataclass(frozen=True)
class PositionInfo:
    ticket: int
    symbol: str
    direction: Direction
    volume: float
    open_price: float
    sl: float
    tp: float
    profit: float
    swap: float
    magic: int
    comment: str = ""


@dataclass(frozen=True)
class OrderInfo:
    ticket: int
    symbol: str
    direction: Direction
    volume: float
    price: float
    sl: float
    tp: float
    magic: int
    comment: str


class Broker(Protocol):
    def equity(self) -> float: ...
    def positions(self, magic: int) -> List[PositionInfo]: ...
    def pending_orders(self, magic: int) -> List[OrderInfo]: ...
    def place_limit(self, symbol: str, direction: Direction, volume: float, price: float,
                    sl: float, tp: float, magic: int, comment: str) -> int: ...
    def cancel_order(self, ticket: int) -> bool: ...
    def close_position(self, ticket: int) -> bool: ...
    def closed_items(self, magic: int) -> List[PnlItem]: ...


class PaperBroker:
    """In-memory broker. Limit orders fill when price trades through them. Stop-loss and
    take-profit are not simulated here; the backtester handles that."""

    def __init__(self, balance: float, specs: Dict[str, InstrumentSpec],
                 commission_per_lot: float = 0.0, first_ticket: int = 1000):
        self._initial_balance = balance
        self._specs = specs
        self._commission_per_lot = commission_per_lot
        self._ticket = first_ticket
        self._positions: Dict[int, PositionInfo] = {}
        self._orders: Dict[int, OrderInfo] = {}
        self._last: Dict[str, float] = {}
        self._deals: List[tuple] = []          # (magic, PnlItem)
        self.refuse_close: set = set()         # tickets whose close fails (for testing)

    def _next_ticket(self) -> int:
        self._ticket += 1
        return self._ticket

    def _pnl(self, p: PositionInfo, price: float) -> float:
        spec = self._specs[p.symbol]
        move = (price - p.open_price) if p.direction == Direction.LONG else (p.open_price - price)
        return move / spec.tick_size * spec.tick_value * p.volume

    def _balance(self) -> float:
        return self._initial_balance + sum(item.total for _, item in self._deals)

    def equity(self) -> float:
        floating = sum(self._pnl(p, self._last.get(p.symbol, p.open_price)) for p in self._positions.values())
        return self._balance() + floating

    def positions(self, magic: int) -> List[PositionInfo]:
        out = []
        for p in self._positions.values():
            if p.magic == magic:
                floating = self._pnl(p, self._last.get(p.symbol, p.open_price))
                out.append(replace(p, profit=floating))
        return out

    def pending_orders(self, magic: int) -> List[OrderInfo]:
        return [o for o in self._orders.values() if o.magic == magic]

    def closed_items(self, magic: int) -> List[PnlItem]:
        return [item for m, item in self._deals if m == magic]

    def place_limit(self, symbol, direction, volume, price, sl, tp, magic, comment) -> int:
        ticket = self._next_ticket()
        self._orders[ticket] = OrderInfo(ticket, symbol, direction, volume, price, sl, tp, magic, comment)
        return ticket

    def cancel_order(self, ticket: int) -> bool:
        return self._orders.pop(ticket, None) is not None

    def close_position(self, ticket: int) -> bool:
        if ticket in self.refuse_close or ticket not in self._positions:
            return False
        p = self._positions.pop(ticket)
        realized = self._pnl(p, self._last.get(p.symbol, p.open_price))
        self._deals.append((p.magic, PnlItem(profit=realized, swap=p.swap)))
        return True

    def on_bar(self, symbol: str, high: float, low: float, close: float) -> List[int]:
        """Feed a price bar. Fills any pending limit the bar trades through. Returns fill tickets."""
        self._last[symbol] = close
        filled = []
        for ticket, o in list(self._orders.items()):
            if o.symbol != symbol:
                continue
            crossed = (o.direction == Direction.LONG and low <= o.price) or \
                      (o.direction == Direction.SHORT and high >= o.price)
            if crossed:
                del self._orders[ticket]
                self._positions[ticket] = PositionInfo(ticket, symbol, o.direction, o.volume,
                                                       o.price, o.sl, o.tp, 0.0, 0.0,
                                                       o.magic, o.comment)
                commission = self._commission_per_lot * o.volume
                self._deals.append((o.magic, PnlItem(commission=-commission)))
                filled.append(ticket)
        return filled


@dataclass(frozen=True)
class AuditEvent:
    at: str
    event: str
    data: dict


class ExecutionGateway:
    """Places orders idempotently. Resubmitting the same setup key returns the original ticket."""

    def __init__(self, broker: Broker, magic: int):
        self.broker = broker
        self.magic = magic
        self.submitted: Dict[str, int] = {}
        self.audit: List[AuditEvent] = []

    def log(self, event: str, **data) -> None:
        self.audit.append(AuditEvent(datetime.now(timezone.utc).isoformat(), event, data))

    def submit(self, decision: Decision, volume: float, *,
               idempotency_key: Optional[str] = None,
               comment_prefix: str = "TA") -> int:
        s = decision.setup
        if s is None:
            raise ValueError("cannot submit a decision without a setup")
        key = idempotency_key or s.key
        if key in self.submitted:
            self.log("duplicate_suppressed", key=key, ticket=self.submitted[key])
            return self.submitted[key]
        comment = f"{comment_prefix}:{key[:12]}"
        ticket = self.broker.place_limit(s.symbol, s.direction, volume, s.entry, s.stop,
                                         s.target, self.magic, comment)
        self.submitted[key] = ticket
        self.log("order_submitted", key=key, setup_key=s.key, ticket=ticket, volume=volume,
                 entry=s.entry, stop=s.stop, target=s.target, rr=s.rr)
        return ticket
