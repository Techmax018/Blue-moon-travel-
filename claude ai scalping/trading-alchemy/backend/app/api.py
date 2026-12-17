"""Health, operator-state, and deterministic-analysis HTTP endpoints."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from typing import List

from fastapi import Depends, FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

from .auth import verify_bearer_token
from .dashboard import get_dashboard_snapshot
from .models import Candle, Direction
from .state import OPERATOR_STATE
from .strategy import evaluate

app = FastAPI(title="Trading Alchemy Engine", version="0.1.0")
require_api_token = verify_bearer_token

# In-memory operator state. Persist to PostgreSQL before production use.
STATE = OPERATOR_STATE


class CandleIn(BaseModel):
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


class AnalyzeRequest(BaseModel):
    symbol: str
    direction: Direction
    htf: List[CandleIn]
    ltf: List[CandleIn]


class KillSwitchRequest(BaseModel):
    enabled: bool


def _to_candles(items: List[CandleIn]) -> List[Candle]:
    out = []
    for i, c in enumerate(items):
        if c.high < c.low or c.high < max(c.open, c.close) or c.low > min(c.open, c.close):
            raise HTTPException(status_code=422, detail=f"candle {i} has inconsistent OHLC")
        out.append(Candle(c.time, c.open, c.high, c.low, c.close, c.volume))
    return out


@app.get("/state")
def state(_: None = Depends(require_api_token)):
    return {**STATE, "monitoring": get_dashboard_snapshot(app)}


@app.post("/kill-switch")
def kill_switch(req: KillSwitchRequest, _: None = Depends(require_api_token)):
    STATE["kill_switch"] = req.enabled
    return STATE


@app.post("/analyze")
def analyze(req: AnalyzeRequest, _: None = Depends(require_api_token)):
    """Analysis only. Returns the deterministic decision, its reasons, and the setup if any.
    Never places an order."""
    decision = evaluate(req.symbol, req.direction, _to_candles(req.htf), _to_candles(req.ltf))
    return jsonable_encoder(asdict(decision))
