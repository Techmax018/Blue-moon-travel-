"""Risk engine. The only component that can authorize an order.

Every check is evaluated and every failing reason is returned, so the dashboard can
show the operator exactly why an order was blocked.

Parameter defaults are ASSUMPTIONS to be confirmed by the operator. The spec leaves
position sizing and daily-loss values open.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Tuple

from .models import Decision, DecisionStatus


@dataclass(frozen=True)
class InstrumentSpec:
    symbol: str
    tick_size: float        # smallest price increment
    tick_value: float       # account-currency value of one tick for 1.0 lot
    volume_min: float = 0.01
    volume_max: float = 100.0
    volume_step: float = 0.01


@dataclass(frozen=True)
class RiskConfig:
    risk_per_trade_pct: float = 0.5        # % of equity risked per setup (assumption)
    max_daily_loss_pct: float = 3.0        # equity drawdown from day start that halts entries
    max_total_open_risk_pct: float = 2.0   # sum of open risk across positions
    max_open_positions: int = 3
    max_data_age_s: float = 60.0
    min_rr: float = 3.0


@dataclass(frozen=True)
class AccountState:
    equity: float
    day_start_equity: float
    open_positions: int
    open_risk_pct: float = 0.0


@dataclass(frozen=True)
class SystemState:
    mode: str                       # "paper" | "demo" | "live"
    live_trading_enabled: bool      # operator must set this explicitly
    kill_switch: bool
    broker_connected: bool
    risk_state_verified: bool
    data_age_s: float
    ea_heartbeat_ok: bool
    basket_liquidating: bool


@dataclass(frozen=True)
class RiskDecision:
    approved: bool
    reasons: Tuple[str, ...]
    volume: float
    risk_amount: float


def position_volume(equity: float, risk_pct: float, entry: float, stop: float,
                    spec: InstrumentSpec) -> float:
    """Lot size that risks at most risk_pct of equity. Rounds DOWN so risk never exceeds target.
    Returns 0.0 when the risk is too small for the broker's minimum lot."""
    distance = abs(entry - stop)
    if distance <= 0 or equity <= 0 or spec.tick_size <= 0:
        return 0.0
    loss_per_lot = distance / spec.tick_size * spec.tick_value
    if loss_per_lot <= 0:
        return 0.0
    raw = equity * (risk_pct / 100.0) / loss_per_lot
    if raw < spec.volume_min:
        return 0.0
    steps = math.floor(raw / spec.volume_step)
    volume = min(steps * spec.volume_step, spec.volume_max)
    if volume < spec.volume_min:
        return 0.0
    return round(volume, 8)


def authorize(decision: Decision, account: AccountState, system: SystemState,
              spec: InstrumentSpec, cfg: RiskConfig,
              seen_keys: Iterable[str] = ()) -> RiskDecision:
    if decision.status != DecisionStatus.ELIGIBLE or decision.setup is None:
        return RiskDecision(False, ("strategy is in STANDBY",), 0.0, 0.0)

    s = decision.setup
    reasons = []

    if system.kill_switch:
        reasons.append("kill switch engaged")
    if system.mode == "live" and not system.live_trading_enabled:
        reasons.append("live trading not enabled by operator")
    if not system.broker_connected:
        reasons.append("broker disconnected")
    if not system.risk_state_verified:
        reasons.append("risk state could not be verified")
    if system.data_age_s > cfg.max_data_age_s:
        reasons.append(f"market data stale ({system.data_age_s:.0f}s old)")
    if not system.ea_heartbeat_ok:
        reasons.append("EA heartbeat missing")
    if system.basket_liquidating:
        reasons.append("basket liquidation in progress")
    if s.key in set(seen_keys):
        reasons.append("duplicate setup: idempotency key already submitted")

    if account.open_positions >= cfg.max_open_positions:
        reasons.append(f"max open positions reached ({cfg.max_open_positions})")

    if account.day_start_equity <= 0:
        reasons.append("invalid day-start equity")
    else:
        drawdown_pct = (account.day_start_equity - account.equity) / account.day_start_equity * 100
        if drawdown_pct >= cfg.max_daily_loss_pct:
            reasons.append(f"daily loss limit reached ({drawdown_pct:.2f}%)")

    if account.open_risk_pct + cfg.risk_per_trade_pct > cfg.max_total_open_risk_pct:
        reasons.append("total open risk would exceed limit")

    if s.rr < cfg.min_rr:
        reasons.append(f"RR {s.rr:.2f} below minimum {cfg.min_rr:.2f}")

    volume = position_volume(account.equity, cfg.risk_per_trade_pct, s.entry, s.stop, spec)
    if volume <= 0:
        reasons.append("position size below broker minimum at configured risk")

    risk_amount = max(account.equity, 0.0) * cfg.risk_per_trade_pct / 100.0
    approved = not reasons
    return RiskDecision(approved, tuple(reasons), volume if approved else 0.0, risk_amount)
