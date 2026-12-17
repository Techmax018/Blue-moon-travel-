"""Authenticated execution API backed by the deterministic strategy and risk gate."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import math
import time
from typing import Callable, Literal, Mapping

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, model_validator

from ..auth import verify_bearer_token
from ..dashboard import _bridge_max_age_seconds
from ..execution import Broker, ExecutionGateway
from ..models import Candle, DecisionStatus, Direction
from ..risk import AccountState, InstrumentSpec, RiskConfig, SystemState, authorize
from ..state import OPERATOR_STATE
from ..strategy import StrategyConfig, evaluate

PLAN_1 = "PLAN_1_FIB_FVG"
PLAN_2 = "PLAN_2_SMC_RETEST"
MAX_TRANCHES = 5
MAX_CUMULATIVE_VOLUME = 0.55

router = APIRouter(
    prefix="/execute",
    tags=["execution"],
    dependencies=[Depends(verify_bearer_token)],
)


class CandleInput(BaseModel):
    time: datetime
    open: float = Field(gt=0, allow_inf_nan=False)
    high: float = Field(gt=0, allow_inf_nan=False)
    low: float = Field(gt=0, allow_inf_nan=False)
    close: float = Field(gt=0, allow_inf_nan=False)
    volume: float = Field(default=0.0, ge=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def validate_ohlc(self) -> "CandleInput":
        if (self.high < self.low or self.high < max(self.open, self.close)
                or self.low > min(self.open, self.close)):
            raise ValueError("inconsistent OHLC values")
        return self

    def to_candle(self) -> Candle:
        return Candle(self.time, self.open, self.high, self.low, self.close, self.volume)


class TrancheOrder(BaseModel):
    tranche_index: int = Field(ge=1, le=MAX_TRANCHES)
    symbol: str = Field(min_length=1)
    action: Literal["BUY", "SELL"]
    volume: float = Field(gt=0, allow_inf_nan=False)
    target_price: float = Field(gt=0, allow_inf_nan=False)


class IndependentExecutionRequest(BaseModel):
    strategy_plan: Literal[PLAN_1, PLAN_2]
    symbol: str = Field(default="XAUUSD", min_length=1)
    tranches: list[TrancheOrder] = Field(min_length=1, max_length=MAX_TRANCHES)
    magic_number: int = Field(default=260001, ge=0)
    max_basket_risk_usd: float = Field(default=500.0, gt=0, allow_inf_nan=False)
    htf: list[CandleInput] = Field(min_length=1)
    ltf: list[CandleInput] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_tranches(self) -> "IndependentExecutionRequest":
        if sum(tranche.volume for tranche in self.tranches) > MAX_CUMULATIVE_VOLUME + 1e-9:
            raise ValueError(f"cumulative tranche volume cannot exceed {MAX_CUMULATIVE_VOLUME:.2f} lots")
        if len({tranche.tranche_index for tranche in self.tranches}) != len(self.tranches):
            raise ValueError("tranche_index values must be unique")
        if any(tranche.symbol != self.symbol for tranche in self.tranches):
            raise ValueError("each tranche symbol must match the request symbol")
        if len({tranche.action for tranche in self.tranches}) != 1:
            raise ValueError("all tranches in one setup must use the same action")
        return self


@dataclass(frozen=True)
class ExecutionRuntime:
    """Server-owned dependencies. Account and system state are never accepted from clients."""

    broker: Broker
    gateway: ExecutionGateway
    specs: Mapping[str, InstrumentSpec]
    risk_config: RiskConfig
    system_state_provider: Callable[[], SystemState]
    day_start_equity_provider: Callable[[], float]
    strategy_config: StrategyConfig = field(default_factory=StrategyConfig)
    open_risk_pct_provider: Callable[[], float] = field(default=lambda: 0.0)


def configure_execution_runtime(
    app: FastAPI,
    runtime: ExecutionRuntime,
    entry_block_provider: Callable[[], bool | int | float],
) -> None:
    """Install the server-side engine runtime and terminal Global Variable bridge.

    The provider must read the local MT5 ``TA_ENTRY_BLOCK`` Global Variable and
    return its current value. Client-supplied headers are intentionally not trusted.
    """
    app.state.ta_execution_runtime = runtime
    app.state.ta_entry_block_provider = entry_block_provider


def _read_entry_block(request: Request) -> bool:
    provider = getattr(request.app.state, "ta_entry_block_provider", None)
    if callable(provider):
        value = provider()
    else:
        snapshot = getattr(request.app.state, "ta_mt5_bridge_snapshot", None)
        received_at = getattr(request.app.state, "ta_mt5_bridge_received_at", None)
        if snapshot is None or received_at is None:
            raise HTTPException(status_code=503, detail="MT5 TA_ENTRY_BLOCK bridge is not configured")
        max_age = _bridge_max_age_seconds()
        if time.monotonic() - received_at > max_age:
            raise HTTPException(status_code=503, detail="MT5 TA_ENTRY_BLOCK bridge data is stale")
        heartbeat_age = snapshot.get("ea_heartbeat_age_seconds")
        if (not isinstance(heartbeat_age, (int, float)) or not math.isfinite(heartbeat_age)
                or heartbeat_age < 0 or heartbeat_age + time.monotonic() - received_at > max_age):
            raise HTTPException(status_code=503, detail="BasketGuard heartbeat is stale or unavailable")
        value = snapshot.get("entry_block")
    if isinstance(value, bool):
        numeric_value = float(value)
    elif isinstance(value, (int, float)) and math.isfinite(value):
        numeric_value = float(value)
    else:
        raise HTTPException(status_code=503, detail="MT5 TA_ENTRY_BLOCK state is unavailable")
    if numeric_value not in (0.0, 1.0):
        raise HTTPException(status_code=503, detail="MT5 TA_ENTRY_BLOCK state is invalid")
    if numeric_value == 1.0:
        raise HTTPException(status_code=423, detail="Entries are blocked by BasketGuard")
    return False


def _runtime(request: Request) -> ExecutionRuntime:
    runtime = getattr(request.app.state, "ta_execution_runtime", None)
    if not isinstance(runtime, ExecutionRuntime):
        raise HTTPException(status_code=503, detail="Execution runtime is not configured")
    return runtime


def _tranche_key(setup_key: str, plan: str, magic: int, index: int) -> str:
    raw_key = f"{plan}:{setup_key}:{magic}:{index}"
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def _execute_through_pipeline(
    request: Request,
    payload: IndependentExecutionRequest,
    expected_plan: str,
) -> dict:
    _read_entry_block(request)
    if payload.strategy_plan != expected_plan:
        raise HTTPException(status_code=422, detail=f"route requires strategy_plan={expected_plan}")
    if payload.strategy_plan == PLAN_1:
        raise HTTPException(
            status_code=501,
            detail="PLAN_1_FIB_FVG is unavailable until its deterministic strategy is implemented",
        )

    runtime = _runtime(request)
    if payload.magic_number != runtime.gateway.magic:
        raise HTTPException(status_code=422, detail="magic_number does not match the configured execution gateway")
    spec = runtime.specs.get(payload.symbol)
    if spec is None:
        raise HTTPException(status_code=422, detail=f"instrument specification is not configured for {payload.symbol}")

    direction = Direction.LONG if payload.tranches[0].action == "BUY" else Direction.SHORT
    htf = [bar.to_candle() for bar in payload.htf]
    ltf = [bar.to_candle() for bar in payload.ltf]
    decision = evaluate(payload.symbol, direction, htf, ltf, runtime.strategy_config)
    if decision.status != DecisionStatus.ELIGIBLE or decision.setup is None:
        raise HTTPException(
            status_code=409,
            detail={"status": decision.status.value, "reasons": list(decision.reasons)},
        )

    setup = decision.setup
    tolerance = spec.tick_size / 2
    if any(abs(tranche.target_price - setup.target) > tolerance for tranche in payload.tranches):
        raise HTTPException(
            status_code=422,
            detail="tranche target_price must match the strategy-approved target",
        )

    system = runtime.system_state_provider()
    if not isinstance(system, SystemState):
        raise HTTPException(status_code=503, detail="Execution system state is unavailable")
    if OPERATOR_STATE["kill_switch"] and not system.kill_switch:
        system = SystemState(
            mode=system.mode,
            live_trading_enabled=system.live_trading_enabled,
            kill_switch=True,
            broker_connected=system.broker_connected,
            risk_state_verified=system.risk_state_verified,
            data_age_s=system.data_age_s,
            ea_heartbeat_ok=system.ea_heartbeat_ok,
            basket_liquidating=system.basket_liquidating,
        )
    # The local MT5 block is authoritative even if an independently supplied
    # system-state snapshot has not yet observed it.
    account_positions = runtime.broker.positions(payload.magic_number)
    account_orders = runtime.broker.pending_orders(payload.magic_number)
    tags = {
        f"TA2:{_tranche_key(setup.key, payload.strategy_plan, payload.magic_number, t.tranche_index)[:12]}"
        for t in payload.tranches
    }
    active = [*account_positions, *account_orders]
    current_batch = [item for item in active if item.comment in tags]
    open_position_units = len(active) - len(current_batch) + (1 if current_batch else 0)

    account = AccountState(
        equity=runtime.broker.equity(),
        day_start_equity=runtime.day_start_equity_provider(),
        open_positions=open_position_units,
        open_risk_pct=runtime.open_risk_pct_provider(),
    )
    risk = authorize(
        decision,
        account,
        system,
        spec,
        runtime.risk_config,
        # Gateway leg keys are the idempotency check for this batch. The strategy
        # setup key itself is not used as a duplicate blocker so a retry can resume.
        seen_keys=(),
    )
    if not risk.approved:
        raise HTTPException(status_code=409, detail={"status": "RISK_REJECTED", "reasons": list(risk.reasons)})

    requested_volume = sum(tranche.volume for tranche in payload.tranches)
    if requested_volume > risk.volume + 1e-9:
        raise HTTPException(
            status_code=409,
            detail={
                "status": "RISK_REJECTED",
                "reasons": [f"requested volume {requested_volume:.2f} exceeds risk-approved volume {risk.volume:.2f}"],
            },
        )
    risk_per_lot = abs(setup.entry - setup.stop) / spec.tick_size * spec.tick_value
    proposed_risk = requested_volume * risk_per_lot
    if proposed_risk > payload.max_basket_risk_usd:
        raise HTTPException(
            status_code=409,
            detail={
                "status": "RISK_REJECTED",
                "reasons": [
                    f"risk to stop {proposed_risk:.2f} exceeds request cap "
                    f"{payload.max_basket_risk_usd:.2f}"
                ],
            },
        )

    tickets = []
    for tranche in payload.tranches:
        key = _tranche_key(setup.key, payload.strategy_plan, payload.magic_number, tranche.tranche_index)
        tickets.append(
            runtime.gateway.submit(
                decision,
                tranche.volume,
                idempotency_key=key,
                comment_prefix="TA2",
            )
        )
    return {
        "status": "SUBMITTED",
        "strategy_plan": payload.strategy_plan,
        "setup_key": setup.key,
        "tickets": tickets,
        "submitted_volume": requested_volume,
        "risk_to_stop_usd": proposed_risk,
    }


@router.post("/plan-1-fib-fvg")
def execute_plan_1(payload: IndependentExecutionRequest, request: Request) -> dict:
    _read_entry_block(request)
    if payload.strategy_plan != PLAN_1:
        raise HTTPException(status_code=422, detail=f"route requires strategy_plan={PLAN_1}")
    raise HTTPException(
        status_code=501,
        detail="PLAN_1_FIB_FVG is unavailable until its deterministic strategy is implemented",
    )


@router.post("/plan-2-smc-retest")
def execute_plan_2(payload: IndependentExecutionRequest, request: Request) -> dict:
    return _execute_through_pipeline(request, payload, PLAN_2)


@router.post("/scale-in")
def execute_scale_in(payload: IndependentExecutionRequest, request: Request) -> dict:
    if payload.strategy_plan == PLAN_1:
        _read_entry_block(request)
        raise HTTPException(
            status_code=501,
            detail="PLAN_1_FIB_FVG is unavailable until its deterministic strategy is implemented",
        )
    return _execute_through_pipeline(request, payload, PLAN_2)
