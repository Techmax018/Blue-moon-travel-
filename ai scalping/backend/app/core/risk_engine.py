"""Risk engine — the SOLE authorization gate for orders.

No AI component may bypass this engine. Every order request must pass
through `authorize()`; anything unverifiable is blocked.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from .models import AccountState, BasketState


class RiskBlock(Exception):
    """Raised when an order is not authorized."""


@dataclass
class RiskConfig:
    risk_per_trade_pct: float = 1.0        # % of balance risked per trade
    min_rr: float = 3.0
    max_open_positions: int = 5
    max_exposure_lots: float = 2.0
    daily_loss_limit_pct: float = 5.0      # % of day-start balance
    basket_stop_loss: float = -500.0       # USD net basket P/L trigger
    basket_take_profit: float = 1500.0     # USD net basket P/L trigger
    max_spread_points: int = 50
    live_trading: bool = False             # hard OFF until operator enables
    mode: str = "backtest"                 # backtest | demo | live


@dataclass
class RiskDecision:
    authorized: bool
    reasons: list = field(default_factory=list)
    position_volume: Optional[float] = None
    engine_state: str = "STANDBY"


def position_volume(balance: float, risk_pct: float, entry: float,
                    stop: float, contract_size: float = 100.0,
                    pip_value_per_lot: Optional[float] = None) -> float:
    """Volume so that (entry-stop) loss equals risk_pct of balance."""
    risk_amount = balance * risk_pct / 100.0
    stop_distance = abs(entry - stop)
    if stop_distance <= 0:
        raise RiskBlock("invalid stop distance: zero or negative")
    if pip_value_per_lot is not None:
        per_lot_risk = stop_distance * pip_value_per_lot
    else:
        per_lot_risk = stop_distance * contract_size
    if per_lot_risk <= 0:
        raise RiskBlock("invalid per-lot risk: zero or negative")
    vol = risk_amount / per_lot_risk
    # floor to 2 decimals, never round UP into more risk
    return math.floor(vol * 100) / 100


def basket_status(basket: BasketState, cfg: RiskConfig) -> str:
    """active | take_profit_hit | stop_loss_hit | liquidating"""
    if basket.liquidating:
        return "liquidating"
    if basket.net_pnl <= cfg.basket_stop_loss:
        return "stop_loss_hit"
    if basket.net_pnl >= cfg.basket_take_profit:
        return "take_profit_hit"
    return "active"


def authorize(
    decision_request: dict,
    account: AccountState,
    basket: BasketState,
    cfg: RiskConfig,
    validation_engine_state: str,
    data_is_live: bool,
) -> RiskDecision:
    """Full risk gate. `decision_request` needs symbol, entry, stop,
    volume_hint (optional), spread_points."""
    reasons: list = []

    def deny(r: str) -> RiskDecision:
        return RiskDecision(authorized=False, reasons=reasons + [r], engine_state="BLOCKED")

    if not cfg.live_trading and cfg.mode == "live":
        return deny("live trading flag mismatch")
    if cfg.mode == "live" and not cfg.live_trading:
        return deny("LIVE_TRADING is disabled; operator must enable it explicitly")
    if not account.connection_alive:
        return deny("broker connection down")
    if account.last_tick_age_seconds is None or account.last_tick_age_seconds > 120:
        return deny("market data stale (tick age > 120s)")
    if not data_is_live:
        return deny("data freshness unverified")
    if validation_engine_state != "ELIGIBLE":
        return deny(f"SMC validation state is {validation_engine_state}, not ELIGIBLE")

    bstatus = basket_status(basket, cfg)
    if bstatus in ("liquidating", "stop_loss_hit", "take_profit_hit"):
        return deny(f"basket state {bstatus}: new entries blocked")

    if len(account.positions) >= cfg.max_open_positions:
        return deny(f"max open positions ({cfg.max_open_positions}) reached")

    daily_limit = account.balance * cfg.daily_loss_limit_pct / 100.0
    if account.realized_pnl_today <= -daily_limit:
        return deny(f"daily loss limit hit ({account.realized_pnl_today:.2f})")

    spread = decision_request.get("spread_points", 0)
    if spread > cfg.max_spread_points:
        return deny(f"spread {spread} > max {cfg.max_spread_points}")

    volume = decision_request.get("volume_hint")
    if volume is None:
        try:
            volume = position_volume(
                account.balance, cfg.risk_per_trade_pct,
                decision_request["entry"], decision_request["stop"])
        except RiskBlock as e:
            return deny(str(e))
    if volume <= 0:
        return deny("computed volume is zero")
    exposure = sum(p.volume for p in account.positions) + volume
    if exposure > cfg.max_exposure_lots:
        return deny(f"exposure {exposure:.2f} lots > max {cfg.max_exposure_lots}")

    return RiskDecision(
        authorized=True, reasons=["all risk checks passed"],
        position_volume=volume, engine_state="AUTHORIZED")
