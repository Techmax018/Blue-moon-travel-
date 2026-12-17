# Trading Alchemy Engine

AI-assisted Forex and Gold trading engine. Smart Money Concepts (SMC) detection, a
deterministic strategy and risk gate, an idempotent execution pipeline, and basket
protection that runs inside MetaTrader 5.

**Core principle:** AI provides market intelligence; SMC rules validate setups; the risk
engine authorizes orders; MT5 executes them; the EA enforces basket-level protection.
Nothing bypasses the risk engine.

> Trading with real money can lose the full balance. Keep `TA_MODE=paper` or `demo` until
> you have validated the system on a demo account for an extended period.

## Layout

```
backend/app/
  models.py      domain types: candles, swings, sweeps, FVG, order blocks, setups, decisions
  smc.py         SMC detection (mirrored "bullish space" so long and short share one code path)
  strategy.py    the four SMC conditions + HTF bias + RR gate -> ELIGIBLE or STANDBY(reason)
  risk.py        position sizing (rounds down) and the authorization gate (reports every reason)
  basket.py      net basket P/L (no double counting), exit decisions, verified liquidation
  execution.py   broker protocol, paper broker with limit fills, idempotent order gateway, audit log
  engine.py      pipeline: strategy -> risk -> execution; basket cycle
  backtest.py    event-driven backtester: spread, commission, slippage, gap fills, expiry, shared risk gate
  data.py        MT5 CSV/TSV loader, clock-aligned resampling, labelled synthetic generator
  mt5_broker.py  MetaTrader 5 adapter implementing the Broker protocol (orders disabled by default)
  api.py         FastAPI: health, state, kill switch, /analyze
  main.py        canonical ASGI app; registers the authenticated execution router
  routers/execution.py  plan-2 strategy/risk/idempotent scale-in endpoints
  dashboard.py  standalone dark-mode operations page; live values supplied by a trusted provider
backend/tests/   unit suite with hand-built fixtures
ea/BasketGuard.mq5   MT5 Expert Advisor: basket stop/TP, cancels pending, verifies flat, heartbeat
ea/DashboardBridge.mq5  read-only local MT5 telemetry publisher for the dashboard
.env.example     configuration template
```

## Run the tests

```bash
cd backend
python3 -m unittest discover -s tests -v
```

The trading core uses only the Python standard library. API and dashboard tests
also require the packages in `backend/requirements.txt`.

## Run a backtest on real MT5 history

Export M15 bars from MT5 (History Center, then Export) for XAUUSD or a major pair, then:

```python
from app.backtest import run_backtest, BacktestConfig
from app.data import load_csv
from app.risk import InstrumentSpec

bars = load_csv("XAUUSD_M15.csv")
spec = InstrumentSpec("XAUUSD", tick_size=0.01, tick_value=1.0)   # copy from your broker's symbol spec
res = run_backtest(bars, spec, BacktestConfig(spread=0.30, commission_per_lot=7.0),
                   data_note="XAUUSD M15 MT5 export, 2024-2025")
print(res.metrics)
print(res.outcomes)
print(res.standby_reasons)   # why the strategy did not set up, sorted by frequency
```

Check `spec` against your broker's contract size and tick value, and set `spread` from the
exported spread column. Results are only as good as the data and cost assumptions.

## Run the API (after `pip install -r backend/requirements.txt`)

Configure `TA_API_TOKEN` in the backend process environment with a private random
secret of at least 32 characters (for example, `openssl rand -hex 32`). Do not put
this token in frontend code or commit a real value. `/health` is public; `/state`,
`/kill-switch`, `/analyze`, and all `/execute/*` routes require
`Authorization: Bearer <token>`. The API fails closed with HTTP 503 if the token
is missing or too short, and returns 401 for missing or invalid credentials.

```bash
cd backend
uvicorn --env-file .env app.main:app --reload
# Send Authorization: Bearer "$TA_API_TOKEN" to protected routes.
# /analyze returns only the deterministic decision and never places an order.
# Open http://127.0.0.1:8000/dashboard for the monitoring UI.
```

The dashboard polls `/health` and authenticated `/state` every two seconds. It
serves the static page without authentication; the operator enters the bearer
token in the page, where it stays in memory only. `backend/.env` is loaded by
the command above and contains separate API and MT5 bridge secrets. It is
ignored by Git and must stay private.

To configure local MT5 telemetry on the same Windows host:

1. Copy `TA_MT5_BRIDGE_TOKEN` from `backend/.env` into
   `%APPDATA%\MetaQuotes\Terminal\Common\Files\TA_MT5_BRIDGE_TOKEN.txt`.
2. In MT5, add `http://127.0.0.1:8001` to Options → Expert Advisors →
   "Allow WebRequest for listed URL".
3. Compile and attach `ea/DashboardBridge.mq5` to a chart. It sends read-only
   account, basket, heartbeat, and tranche data over loopback.
4. Compile and attach `ea/BasketGuard.mq5` as the basket-protection EA, then
   attach `ea/DashboardBridge.mq5` to publish telemetry.
5. Open `/dashboard`, enter `TA_API_TOKEN` from `backend/.env`, and connect.

The bridge EA never submits, modifies, or closes orders. Dashboard data becomes
unavailable when its heartbeat/telemetry is stale. The execution API can use the
same authenticated bridge snapshot for `TA_ENTRY_BLOCK`; it still requires its
separately configured server-side execution runtime.

### Execution API

`POST /execute/plan-2-smc-retest` and `POST /execute/scale-in` accept HTF/LTF
candles and one to five same-direction tranches. Plan 2 runs through the existing
SMC evaluator, risk authorization, then the idempotent gateway. The aggregate
volume cannot exceed 0.55 lots or the risk-approved size, and each tranche target
must match the strategy-approved target. A scale-in batch counts as one setup for
the configured open-position gate. `POST /execute/plan-1-fib-fvg` is protected but
returns 501 until a deterministic Fib/FVG strategy is implemented.

The execution endpoints fail closed until startup code calls
`configure_execution_runtime(app, runtime, entry_block_provider)` from
`app.routers.execution`. The runtime must contain server-owned broker, risk,
system-state, and account-state providers. The entry-block provider must read the
local MT5 `TA_ENTRY_BLOCK` Global Variable and return `0` or `1`; caller-supplied
headers are not trusted. No bridge or execution runtime is configured by default.
The EA or MT5 bridge must still be verified on a demo account before enabling
orders.

## Verification status

| Component | Status |
|---|---|
| SMC detection, strategy, STANDBY reasons | Built. Tested (synthetic fixtures, long and mirrored short). |
| Risk engine: sizing, every block reason | Built. Tested. |
| Basket P/L, thresholds, liquidation, failed-close reporting | Built. Tested on the paper broker. |
| Idempotent execution and end-to-end pipeline | Built. Tested on the paper broker. |
| FastAPI layer (`app/main.py`, `app/api.py`) | Bearer-token authentication on protected routes; `/health` stays public. Execution routes require explicit server-side runtime and MT5 entry-block bridge configuration. |
| FastAPI dashboard (`/dashboard`) | Standalone dark-mode page and authenticated loopback MT5 snapshot bridge are built and tested. |
| MQL5 EAs (`ea/BasketGuard.mq5`, `ea/DashboardBridge.mq5`) | Source present. **Not compiled or run here**: compile both in MetaEditor and verify on a demo account. |
| MT5 Python adapter (`mt5_broker.py`) | Built. Mapping, request construction, volume normalisation, idempotency and the disabled-by-default order gate are tested against an injected fake `MetaTrader5` module. **Not run against a real terminal here.** |
| AI analyst (LLM explanations) | **Not built.** The spec says AI explains and never overrides rules. |
| React dashboard | **Not built.** |
| PostgreSQL persistence | **Not built.** State is in memory. |
| Historical backtester (`backtest.py`) | Built. Hand-computed fills, exits, P/L and expiry are tested. Models constant spread, commission, slippage, gap fills and conservative stop-first ordering. **Uses bar data, not tick data**, so intrabar order is an assumption. No edge has been demonstrated: run it on real history before trusting any result. |
| News filter, manual kill switch in EA | Kill switch exists in the API and risk engine. News filter is **not built**. |

## Decisions the spec left open (defaults, change them deliberately)

- **Position sizing:** risk `0.5%` of equity per setup, rounded down to the broker's volume step.
- **Daily loss limit:** `3%` drawdown from day-start equity halts new entries. Resetting the day-start equity is not yet automated.
- **Basket stop:** `-$500` in account currency, as specified. Not a guaranteed maximum loss: gaps and slippage can exceed it.
- **Basket take-profit:** disabled unless `InpBasketTakeUSD` is set.
- **Stop loss:** below the liquidity sweep low or the order block low, whichever is lower, minus `0.1 × ATR`.
- **Entry:** limit at the midpoint of the order block.
- **Target:** the nearest confirmed swing high beyond the broken structure high. Trades whose RR to that target is below 3:1 are rejected.
- **Evidence score:** a heuristic for ranking only. It is not a probability of profit. Calibrate it against backtests before relying on it.

## Known limitations to address before live use

1. The sweep-depth and stop-buffer ATR use the ATR at the end of the series. Displacement uses ATR at its own candle. Make these consistent.
2. A setup needs at least one candle after the displacement to confirm the FVG.
3. Idempotency is per process. After a crash mid-submission, reconcile by order comment (`TA:<key prefix>`) before resubmitting.
4. The EA clears the entry-block flag automatically once the basket is verified flat. The backend must re-run the risk checks rather than trust that flag alone.
5. `HistorySelect` runs every timer tick in the EA. Cache it if it's slow on your broker.
6. Commission handling assumes the broker books commission on the entry deal. Verify this on your broker's demo.

## Next steps, in order

1. Run the backtester on at least two years of real M15 history per symbol. Review the standby reasons and the out-of-sample split before anything else.
2. Compile `ea/BasketGuard.mq5` in MetaEditor and run it on a demo account with one small position. Confirm the basket P/L matches the terminal.
3. Run `run_cycle` with `MT5Broker(allow_orders=True)` on a demo account only, with live data. This needs a small scheduler loop, which is not yet written.
4. Add PostgreSQL persistence, the news filter, and the React dashboard.
The local `backend/.env` contains distinct, randomly generated API and MT5 bridge
tokens. Keep it private and out of version control. On Windows, place the value of
`TA_MT5_BRIDGE_TOKEN` from that file in
`%APPDATA%\\MetaQuotes\\Terminal\\Common\\Files\\TA_MT5_BRIDGE_TOKEN.txt`, then
allow `http://127.0.0.1:8001` under MT5 Options → Expert Advisors → WebRequest.
Compile and attach `ea/DashboardBridge.mq5` to a chart. It sends read-only
telemetry over loopback; the bridge EA never sends, edits, or closes orders.
