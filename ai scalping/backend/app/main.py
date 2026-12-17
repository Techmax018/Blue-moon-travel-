"""FastAPI application — Trading Alchemy Engine.

Endpoints for the AI dashboard: market intelligence, signal engine,
live terminal data, basket manager, risk monitor, trade journal and
system health. Starts in backtesting/demo mode; live trading is
disabled until the operator explicitly enables it.
"""
from __future__ import annotations

import logging
import os
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Trading Alchemy Engine", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("TAE_ALLOWED_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Settings & safety state (in production backed by Postgres `settings` table)

class RuntimeSettings(BaseModel):
    mode: str = "backtest"            # backtest | demo | live
    live_trading: bool = False        # hard OFF until operator enables
    risk_per_trade_pct: float = 1.0
    min_rr: float = 3.0
    basket_stop_loss: float = -500.0
    basket_take_profit: float = 1500.0
    max_open_positions: int = 5
    max_spread_points: int = 50


SETTINGS = RuntimeSettings()
API_KEY = os.environ.get("TAE_API_KEY")   # secrets never in the frontend


def require_api_key(x_api_key: Optional[str] = Header(default=None)):
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="invalid API key")


# ---------------------------------------------------------------------------
# Schemas

class SignalOut(BaseModel):
    symbol: str
    direction: str
    engine_state: str = Field(description="STANDBY | ELIGIBLE | BLOCKED")
    confidence: float = Field(description="evidence score 0..1, NOT a profit probability")
    entry: float
    stop_loss: float
    take_profit: float
    risk_reward: float
    rationale: str
    rejected_for: list[str] = []


class BasketOut(BaseModel):
    net_pnl: float
    realized_pnl: float
    open_profit: float
    open_swap: float
    open_commission: float
    open_fees: float
    stop_loss_threshold: float
    take_profit_threshold: float
    liquidating: bool
    note: str = ("The -$500 stop-loss threshold is a loss TRIGGER, not a guaranteed "
                 "maximum loss; slippage and gaps can cause the realized loss to exceed it.")


class HealthOut(BaseModel):
    mt5_connection: bool
    data_freshness_seconds: Optional[float]
    ai_service: str
    ea_heartbeat_age_seconds: Optional[float]
    mode: str
    live_trading: bool


class EnableLiveRequest(BaseModel):
    operator_key: str = Field(description="operator secret from env, never from frontend")
    confirm_backtesting_off: bool


# ---------------------------------------------------------------------------
# Endpoints

@app.get("/api/health", response_model=HealthOut)
def health():
    # In production these come from the live MT5 client and EA heartbeats.
    return HealthOut(
        mt5_connection=False,
        data_freshness_seconds=None,
        ai_service="ok",
        ea_heartbeat_age_seconds=None,
        mode=SETTINGS.mode,
        live_trading=SETTINGS.live_trading)


@app.get("/api/signals/latest", response_model=list[SignalOut])
def latest_signals(_=Depends(require_api_key)):
    return []  # populated by the analysis loop


@app.get("/api/basket", response_model=BasketOut)
def basket(_=Depends(require_api_key)):
    return BasketOut(
        net_pnl=0.0, realized_pnl=0.0, open_profit=0.0, open_swap=0.0,
        open_commission=0.0, open_fees=0.0,
        stop_loss_threshold=SETTINGS.basket_stop_loss,
        take_profit_threshold=SETTINGS.basket_take_profit,
        liquidating=False)


@app.post("/api/settings/enable-live")
def enable_live(req: EnableLiveRequest, _=Depends(require_api_key)):
    """Live trading stays disabled until the operator explicitly enables it."""
    operator_key = os.environ.get("TAE_OPERATOR_KEY")
    if not operator_key or req.operator_key != operator_key:
        raise HTTPException(status_code=403, detail="operator authorization required")
    if not req.confirm_backtesting_off:
        raise HTTPException(status_code=400, detail="operator must confirm mode transition")
    SETTINGS.mode = "live"
    SETTINGS.live_trading = True
    return {"mode": SETTINGS.mode, "live_trading": SETTINGS.live_trading}


@app.post("/api/settings/disable-live")
def disable_live(_=Depends(require_api_key)):
    SETTINGS.live_trading = False
    if SETTINGS.mode == "live":
        SETTINGS.mode = "demo"
    return {"mode": SETTINGS.mode, "live_trading": SETTINGS.live_trading}


@app.get("/api/settings")
def get_settings(_=Depends(require_api_key)):
    return SETTINGS
