# Trading Alchemy Engine

AI-powered Forex & Gold (XAUUSD) trading platform: Smart Money Concepts
(SMC) analysis, rule-based validation, autonomous MT5 execution, and
basket-level protection.

**Core principle:** AI provides market intelligence; SMC rules validate
setups; the risk engine authorizes orders; MT5 executes them; and the EA
enforces basket-level protection. No AI component may bypass the risk
engine.

## Repository layout

```
trading-alchemy-engine/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── smc/
│   │   │   │   ├── models.py        # Candle, LiquiditySweep, StructureBreak, FVG, OB, TradeSetup
│   │   │   │   ├── liquidity.py     # swing points + liquidity sweep detection
│   │   │   │   ├── structure.py     # MSS/CHoCH with mandatory candle-BODY close
│   │   │   │   ├── fvg.py           # fair value gaps + displacement test
│   │   │   │   ├── order_block.py   # order blocks tied to displacement
│   │   │   │   └── setup.py         # regime classification, setup assembly, rule validation
│   │   │   ├── risk_engine.py       # SOLE order authorization gate
│   │   │   ├── ai_service.py        # annotation/scoring ONLY — never upgrades status
│   │   │   ├── mt5_client.py        # MT5Client interface, MockMT5Client, LiveMT5Client
│   │   │   └── models.py            # Position, PendingOrder, AccountState, BasketState
│   │   ├── execution_engine.py      # validation -> annotation -> risk -> idempotent submit
│   │   ├── basket_manager.py        # -$500 global SL / global TP, cancel, verify, report
│   │   ├── backtester.py            # spread, commission, swap, slippage, limit-fill model
│   │   ├── db_schema.py             # PostgreSQL schema (trades, signals, audit…)
│   │   └── main.py                  # FastAPI app (dashboard endpoints)
│   ├── tests/                       # pytest suite (SMC, risk, execution, basket, backtest)
│   └── requirements.txt
├── frontend/                        # React + TypeScript + Vite dashboard
│   └── src/
│       ├── App.tsx                  # dashboard layout
│       ├── api.ts                   # no secrets in frontend; session token only
│       ├── useWebSocket.ts          # real-time updates with auto-reconnect
│       └── components/
│           ├── SignalEngine.tsx     # AI Market Analyst + AI Signal Engine
│           ├── LiveTerminal.tsx     # real broker candles + SMC overlays
│           ├── BasketManager.tsx    # net P/L, thresholds, liquidation state
│           ├── RiskMonitor.tsx      # exposure, limits, warnings
│           ├── TradeJournal.tsx     # snapshots, decisions, execution details
│           └── SystemHealth.tsx     # MT5 connection, data freshness, EA heartbeat
├── mt5_ea/
│   └── TradingAlchemyEA.mq5         # broker-side execution + in-EA basket protection
├── db/init.sql                      # schema applied via docker-compose
├── docker-compose.yml               # Postgres (and optionally the backend)
└── .env.example
```

## Safety model

| Layer | Role | Can it place orders? |
|---|---|---|
| AI service | Annotates, scores, explains | **No** — never changes eligibility |
| SMC validator | Deterministic 4-condition gate | No — produces ELIGIBLE/STANDBY only |
| Risk engine | Sole authorization gate | No — authorizes or blocks |
| Execution engine | Submits idempotent requests | Only after risk authorization |
| MT5 EA | Executes + basket protection | Only commands that passed the backend gate |

A trade is eligible **only** when all four SMC conditions are confirmed:

1. Valid liquidity sweep (stop-run with an inside close).
2. Confirmed MSS/CHoCH with a candle-**body** close (wick-only pokes rejected).
3. Displacement-created fair value gap (gap without displacement fails).
4. Valid, unmitigated order block associated with the displacement.

Plus: alignment with H4 higher-timeframe bias, minimum **3:1** risk-to-reward,
fresh live data, spread within limits, and all risk checks. Anything missing,
conflicting or uncertain → **STANDBY**.

### Basket manager
- Global stop-loss trigger at **−$500 USD** net basket P/L (a *trigger*, not a
  guaranteed maximum loss — slippage/gaps can make the realized loss exceed it).
- Global take-profit trigger (configurable, default +$1500).
- Close ALL positions, cancel associated pending orders, verify closure,
  report failed close attempts.
- Net P/L = realized + unrealized + swap + commission + fees, counted once.
- Basket protection runs **inside the EA** so it survives web/backend disconnects.
- No martingale, grid averaging, or loss-recovery multipliers.

## Setup

### 1. Database

```bash
docker compose up -d db          # Postgres with db/init.sql applied
```

Or apply `db/init.sql` manually: `psql -f db/init.sql`.

### 2. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env                              # fill in secrets
uvicorn app.main:app --reload --port 8000
```

> `MetaTrader5` (Python) is **Windows-only**. Run the live backend on a
> Windows host with the MT5 terminal installed, or keep the default
> backtest/demo mode (which uses `MockMT5Client`) anywhere.

### 3. Tests

```bash
cd backend && python -m pytest -q
```

### 4. Frontend

```bash
cd frontend
npm install
npm run dev          # http://localhost:5173, proxies /api and /ws to :8000
```

### 5. MT5 EA

1. Copy `mt5_ea/TradingAlchemyEA.mq5` to `<MT5 Data Folder>\MQL5\Experts\`.
2. Compile in MetaEditor (F7). Place it on the trading chart.
3. Inputs: basket SL (default −500), basket TP (default +1500), magic filter
   (default 770077 — must match the backend), poll interval, heartbeat interval.
4. The EA watches `<Terminal>\Files\TAE\commands\*.json` for backend-issued
   commands (idempotent via `client_order_id`) and writes
   `TAE\heartbeat.txt` + `TAE\ea_log.txt` for System Health monitoring.

### 6. Going live

Live trading is **disabled by default** (`LIVE_TRADING=false`, mode
`backtest`). The operator must explicitly enable it:

```bash
curl -X POST http://localhost:8000/api/settings/enable-live \
  -H "X-API-Key: $TAE_API_KEY" \
  -d '{"operator_key": "$TAE_OPERATOR_KEY", "confirm_backtesting_off": true}'
```

Start in backtesting/demo mode first; validate the backtester with realistic
spreads, commissions, swaps, slippage and limit-fill assumptions before
enabling live.

## What is verified vs unverified

**Verified in this repo:** the full pytest suite passes (SMC detectors,
rule validation, risk gate, AI-annotation invariants, execution blocking,
mock idempotency, basket liquidation/no-double-count, backtester cost model)
and the frontend TypeScript typechecks.

**Unverified here (requires your environment):**
- EA compilation in MetaEditor (Windows/MetaTrader 5 only).
- Live broker connectivity, real fills, real spreads/swaps.
- Frontend runtime against a live backend (typecheck only in CI-style env).
- LLM-backed narrative generation (the annotation layer ships a deterministic
  scoring/explanation core; wire an LLM provider behind `AIConfig` if desired,
  but it can never change eligibility).

## Disclaimer

Trading leveraged products carries substantial risk. AI confidence scores are
evidence scores, **not** probabilities of profit. The −$500 basket threshold is
a loss *trigger*, not a guaranteed maximum loss. All balances, prices, positions
and P/L come from live broker data — nothing in this platform fabricates
trading results.
