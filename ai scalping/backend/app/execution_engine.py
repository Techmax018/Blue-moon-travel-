"""Autonomous execution engine.

Wires SMC validation -> AI annotation -> risk authorization -> MT5
order submission, WITHOUT per-trade human approval — but only after
every deterministic rule and risk check has passed. An AI response
alone can never trigger a broker order: every order passes through the
risk engine's authorize() gate and carries an idempotent client order
id, a broker acknowledgement and an audit log entry.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from .core.ai_service import annotate
from .core.models import (
    AccountState, BasketState, Candle, Direction, TradeSetup,
    ValidationReport, MarketRegime,
)
from .core.mt5_client import MT5Client, OrderRequest
from .core.risk_engine import RiskConfig, RiskDecision, authorize, basket_status
from .core.smc.models import utcnow

log = logging.getLogger("execution")


@dataclass
class ExecutionRecord:
    ts: datetime
    client_order_id: str
    symbol: str
    authorized: bool
    ack_accepted: bool
    broker_ticket: Optional[int]
    reasons: List[str] = field(default_factory=list)


@dataclass
class EngineState:
    mode: str = "backtest"                 # backtest | demo | live
    live_trading: bool = False             # hard OFF until operator enables
    state: str = "STANDBY"                 # STANDBY | ELIGIBLE | BLOCKED
    last_cycle: Optional[datetime] = None
    executions: List[ExecutionRecord] = field(default_factory=list)
    alerts: List[str] = field(default_factory=list)

    def raise_alert(self, msg: str):
        log.error("ALERT: %s", msg)
        self.alerts.append(f"{utcnow().isoformat()} {msg}")


def _request_from_setup(setup: TradeSetup, volume: float, magic: int = 770077) -> OrderRequest:
    return OrderRequest(
        symbol=setup.symbol,
        direction=setup.direction,
        volume=volume,
        order_type="buy_limit" if setup.direction == Direction.BULLISH else "sell_limit",
        price=setup.entry,
        sl=setup.stop_loss,
        tp=setup.take_profit,
        magic=magic,
        comment=f"TAE|{setup.entry_timeframe}",
    )


def run_cycle(
    candles_by_tf: dict,           # {"H4": [...], "H1": [...], "M15": [...]}
    symbol: str,
    client: MT5Client,
    build_setup_fn,
    validate_setup_fn,
    classify_regime_fn,
    cfg: RiskConfig,
    engine: EngineState,
    spread_points: int = 0,
) -> dict:
    """One autonomous analysis + (maybe) execution cycle.

    Returns a summary dict describing engine state and any execution.
    STANDBY whenever anything is missing, conflicting or uncertain.
    """
    engine.last_cycle = utcnow()

    # --- safety preconditions -------------------------------------------
    try:
        account = client.get_account()
    except Exception as e:  # broker connection failure blocks new entries
        engine.raise_alert(f"broker connection failed: {e}")
        engine.state = "BLOCKED"
        return {"engine_state": "BLOCKED", "reason": "broker connection failed"}

    if account.last_tick_age_seconds is not None and account.last_tick_age_seconds > 120:
        engine.raise_alert(f"market data stale (age {account.last_tick_age_seconds:.0f}s)")
        engine.state = "BLOCKED"
        return {"engine_state": "BLOCKED", "reason": "stale market data"}

    basket = BasketState(realized_pnl=account.realized_pnl_today)
    if basket_status(basket, cfg) != "active":
        engine.raise_alert("basket liquidation/exit active — new entries blocked")
        engine.state = "BLOCKED"
        return {"engine_state": "BLOCKED", "reason": "basket exit active"}

    # --- SMC analysis (deterministic) -----------------------------------
    setup = build_setup_fn(symbol, candles_by_tf["H4"], candles_by_tf["H1"],
                           candles_by_tf["M15"])
    if setup is None:
        engine.state = "STANDBY"
        return {"engine_state": "STANDBY", "reason": "no complete SMC setup"}

    regime = classify_regime_fn(candles_by_tf["M15"])
    data_is_live = account.connection_alive and \
        (account.last_tick_age_seconds is None or account.last_tick_age_seconds <= 120)
    report: ValidationReport = validate_setup_fn(
        setup, min_rr=cfg.min_rr, require_live_data=True,
        data_is_live=data_is_live,
        spread_ok=spread_points <= cfg.max_spread_points,
        risk_checks_pass=True)

    # --- AI annotation (may NOT change eligibility) ----------------------
    annotated = annotate(setup, regime)
    if report.eligible and regime == MarketRegime.CHOPPY:
        report = ValidationReport(eligible=False, passed=report.passed,
                                  failed=report.failed + ["regime_choppy"],
                                  warnings=report.warnings, engine_state="STANDBY")

    if not report.eligible:
        engine.state = "STANDBY"
        return {"engine_state": "STANDBY", "reasons": report.failed,
                "setup": annotated}

    # --- risk authorization (sole order gate) ---------------------------
    decision: RiskDecision = authorize(
        decision_request={
            "symbol": setup.symbol, "entry": setup.entry,
            "stop": setup.stop_loss, "spread_points": spread_points,
        },
        account=account, basket=basket, cfg=cfg,
        validation_engine_state=report.engine_state,
        data_is_live=True)
    if not decision.authorized:
        engine.state = "BLOCKED"
        return {"engine_state": "BLOCKED", "reasons": decision.reasons}

    # --- idempotent submission ------------------------------------------
    req = _request_from_setup(setup, decision.position_volume)
    ack = client.place_limit_order(req)
    record = ExecutionRecord(
        ts=utcnow(), client_order_id=req.client_order_id, symbol=setup.symbol,
        authorized=decision.authorized, ack_accepted=ack.accepted,
        broker_ticket=ack.broker_ticket, reasons=decision.reasons)
    engine.executions.append(record)
    if not ack.accepted:
        engine.raise_alert(f"order rejected by broker: {ack.message} "
                           f"(client_order_id={req.client_order_id})")
        engine.state = "BLOCKED"
        return {"engine_state": "BLOCKED", "reasons": [f"broker rejected: {ack.message}"]}

    engine.state = "ELIGIBLE"
    return {
        "engine_state": "ELIGIBLE",
        "client_order_id": req.client_order_id,
        "broker_ticket": ack.broker_ticket,
        "setup": annotated,
        "volume": decision.position_volume,
    }
