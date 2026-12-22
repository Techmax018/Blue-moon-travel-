"""Basket manager — positions are managed as ONE trading basket.

- Configurable basket take-profit on total net basket P/L.
- Close ALL basket positions at the global loss threshold (-$500 USD)
  or the global profit target.
- Cancel associated pending orders on any basket exit.
- Net P/L = realized + unrealized + swap + commission + fees,
  counted once (no double-counting).
- Block new entries during liquidation, verify closes, report failures.
- Individual protective stop-losses stay in place where supported.
- NO martingale, grid averaging, or loss-recovery multipliers.

The basket protection logic below is mirrored inside the MT5 EA so it
keeps operating if the web app or backend disconnects.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import List, Optional

from .core.models import AccountState, BasketState, PendingOrder, Position
from .core.risk_engine import RiskConfig, basket_status

log = logging.getLogger("basket")


@dataclass
class LiquidationResult:
    triggered: bool
    reason: str = ""
    closed_tickets: List[int] = field(default_factory=list)
    failed_tickets: List[int] = field(default_factory=list)
    cancelled_orders: List[int] = field(default_factory=list)
    all_positions_closed: bool = False


def compute_basket(account: AccountState) -> BasketState:
    """Aggregate basket metrics from live broker data.

    Per-position values come straight from PositionGet* equivalents and
    are counted once. `open_fees` is reserved for entry fees not already
    included by the broker's profit/swap fields (e.g. some brokers report
    commission only on the closing deal — those go to realized P/L via
    the execution layer, never added here twice).
    """
    open_profit = sum(p.profit for p in account.positions)
    open_swap = sum(p.swap for p in account.positions)
    open_commission = sum(p.commission for p in account.positions)
    return BasketState(
        realized_pnl=account.realized_pnl_today,
        open_profit=open_profit,
        open_swap=open_swap,
        open_commission=open_commission,
        open_fees=0.0,
    )


def entries_blocked(basket: BasketState, cfg: RiskConfig) -> bool:
    return basket_status(basket, cfg) != "active"


def run_basket_check(
    account: AccountState,
    cfg: RiskConfig,
    client,  # MT5Client
) -> LiquidationResult:
    """One basket protection pass. Mirrored in the MQL5 EA."""
    basket = compute_basket(account)
    status = basket_status(basket, cfg)

    if status == "active":
        return LiquidationResult(triggered=False)

    reason = {
        "stop_loss_hit": f"Global basket stop-loss triggered at net P/L "
                         f"{basket.net_pnl:.2f} <= {cfg.basket_stop_loss:.2f} USD. "
                         f"Note: slippage/gaps can make realized loss exceed the trigger.",
        "take_profit_hit": f"Global basket take-profit reached at net P/L "
                           f"{basket.net_pnl:.2f} >= {cfg.basket_take_profit:.2f} USD.",
        "liquidating": "liquidation already in progress",
    }[status]

    if status == "liquidating":
        return LiquidationResult(triggered=True, reason=reason,
                                 all_positions_closed=False)

    result = LiquidationResult(triggered=True, reason=reason)

    # 1) close all basket positions (individual SLs remain until closed)
    for pos in list(account.positions):
        ok = client.close_position(pos.ticket)
        if ok:
            result.closed_tickets.append(pos.ticket)
        else:
            result.failed_tickets.append(pos.ticket)
            log.error("failed close attempt ticket=%s", pos.ticket)

    # 2) cancel associated pending orders
    for order in list(account.pending_orders):
        if client.cancel_order(order.ticket):
            result.cancelled_orders.append(order.ticket)

    # 3) verify and report: every position must be gone AND no close
    #    attempt may have failed
    fresh = client.get_account()
    remaining = [p.ticket for p in fresh.positions]
    result.failed_tickets.extend(remaining)
    result.all_positions_closed = len(remaining) == 0 and not result.failed_tickets
    if result.failed_tickets:
        log.error("liquidation incomplete: failed tickets=%s — retry next pass",
                  result.failed_tickets)
    return result


def _verify_or_finish(account: AccountState, client, reason: str) -> LiquidationResult:
    """Reconcile after liquidation: verify every position is closed."""
    fresh = client.get_account()
    failed = [p.ticket for p in fresh.positions]
    return LiquidationResult(
        triggered=True, reason=reason,
        failed_tickets=failed,
        all_positions_closed=len(fresh.positions) == 0)
