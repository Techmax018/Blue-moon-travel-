"""Basket manager. Mirrors the logic in the MT5 BasketGuard EA, which is the authoritative
enforcer. This Python version drives the same rules for paper/demo and for tests.

No double counting: open positions contribute their floating profit and accrued swap.
Closed-deal items (realized profit, commission, swap, fees) are taken from deal history.
A position's commission is booked as a deal, so it is never counted twice.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, List, Optional

from .models import PnlItem


class BasketAction(str, Enum):
    HOLD = "HOLD"
    CLOSE_ALL_LOSS = "CLOSE_ALL_LOSS"
    CLOSE_ALL_TP = "CLOSE_ALL_TP"


@dataclass(frozen=True)
class BasketConfig:
    stop_loss_usd: float = -500.0          # must be negative
    take_profit_usd: Optional[float] = None  # must be positive when set

    def __post_init__(self):
        if self.stop_loss_usd >= 0:
            raise ValueError("stop_loss_usd must be negative")
        if self.take_profit_usd is not None and self.take_profit_usd <= 0:
            raise ValueError("take_profit_usd must be positive when set")


def basket_net_pnl(open_items: Iterable[PnlItem], closed_items: Iterable[PnlItem]) -> float:
    return sum(i.total for i in open_items) + sum(i.total for i in closed_items)


def decide_basket_action(net_pnl: float, cfg: BasketConfig) -> BasketAction:
    if net_pnl <= cfg.stop_loss_usd:
        return BasketAction.CLOSE_ALL_LOSS
    if cfg.take_profit_usd is not None and net_pnl >= cfg.take_profit_usd:
        return BasketAction.CLOSE_ALL_TP
    return BasketAction.HOLD


@dataclass
class LiquidationReport:
    flat: bool
    attempts: int
    closed: List[int] = field(default_factory=list)
    cancelled: List[int] = field(default_factory=list)
    failed_closes: List[int] = field(default_factory=list)


def liquidate(broker, magic: int, max_attempts: int = 3) -> LiquidationReport:
    """Cancel all pending orders first so nothing fills mid-liquidation, then close all
    positions. Retries, then verifies the basket is flat and reports any failures."""
    report = LiquidationReport(flat=False, attempts=0)
    for attempt in range(1, max_attempts + 1):
        report.attempts = attempt
        for order in broker.pending_orders(magic):
            if broker.cancel_order(order.ticket):
                report.cancelled.append(order.ticket)
        for pos in broker.positions(magic):
            if broker.close_position(pos.ticket):
                report.closed.append(pos.ticket)
        if not broker.positions(magic) and not broker.pending_orders(magic):
            report.flat = True
            report.failed_closes = []
            return report
    report.failed_closes = [p.ticket for p in broker.positions(magic)]
    return report
