"""PostgreSQL schema for the Trading Alchemy Engine.

Trades, signals, settings, audit history. Applied via psql or Alembic.
"""
SCHEMA_SQL = """
-- Trading Alchemy Engine — PostgreSQL schema
CREATE TABLE IF NOT EXISTS accounts (
    id            SERIAL PRIMARY KEY,
    login         BIGINT NOT NULL,
    server        TEXT NOT NULL,
    currency      TEXT NOT NULL DEFAULT 'USD',
    balance       NUMERIC(18,2),
    equity        NUMERIC(18,2),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (login, server)
);

CREATE TABLE IF NOT EXISTS signals (
    id              SERIAL PRIMARY KEY,
    symbol          TEXT NOT NULL,
    direction       TEXT NOT NULL,          -- bullish | bearish
    bias_timeframe  TEXT NOT NULL,
    entry_timeframe TEXT NOT NULL,
    entry           NUMERIC(18,5),
    stop_loss       NUMERIC(18,5),
    take_profit     NUMERIC(18,5),
    risk_reward     NUMERIC(8,3),
    invalidation    NUMERIC(18,5),
    confidence      NUMERIC(5,4),           -- evidence score 0..1, NOT a profit probability
    rationale       TEXT,
    engine_state    TEXT NOT NULL DEFAULT 'STANDBY',
    rejected_for    TEXT[],
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_signals_symbol_created ON signals (symbol, created_at DESC);

CREATE TABLE IF NOT EXISTS orders (
    id               SERIAL PRIMARY KEY,
    client_order_id  TEXT NOT NULL UNIQUE,   -- idempotency key
    signal_id        INT REFERENCES signals(id),
    symbol           TEXT NOT NULL,
    direction        TEXT NOT NULL,
    order_type       TEXT NOT NULL,          -- buy_limit | sell_limit
    volume           NUMERIC(12,2),
    price            NUMERIC(18,5),
    sl               NUMERIC(18,5),
    tp               NUMERIC(18,5),
    magic            INT,
    broker_ticket    BIGINT,
    ack_retcode      INT,
    ack_message      TEXT,
    submitted_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_orders_magic ON orders (magic);

CREATE TABLE IF NOT EXISTS positions (
    id             SERIAL PRIMARY KEY,
    order_id       INT REFERENCES orders(id),
    broker_ticket  BIGINT UNIQUE,
    symbol         TEXT NOT NULL,
    direction      TEXT NOT NULL,
    volume         NUMERIC(12,2),
    entry_price    NUMERIC(18,5),
    exit_price     NUMERIC(18,5),
    sl             NUMERIC(18,5),
    tp             NUMERIC(18,5),
    realized_pnl   NUMERIC(18,2),            -- incl. commission + swap, counted once
    opened_at      TIMESTAMPTZ,
    closed_at      TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_positions_ticket ON positions (broker_ticket);

CREATE TABLE IF NOT EXISTS basket_events (
    id            SERIAL PRIMARY KEY,
    event_type    TEXT NOT NULL,   -- take_profit_hit | stop_loss_hit | liquidation_start | liquidation_complete | failed_close
    net_pnl       NUMERIC(18,2),
    detail        TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS settings (
    key    TEXT PRIMARY KEY,
    value  JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- seeded defaults: risk_per_trade_pct, min_rr, basket_stop_loss (-500),
-- basket_take_profit, max_open_positions, mode ('backtest'), LIVE_TRADING (false)

CREATE TABLE IF NOT EXISTS audit_log (
    id         SERIAL PRIMARY KEY,
    actor      TEXT NOT NULL,       -- ai_service | risk_engine | execution | ea | operator
    action     TEXT NOT NULL,
    payload    JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log (created_at DESC);

CREATE TABLE IF NOT EXISTS ea_heartbeats (
    id          SERIAL PRIMARY KEY,
    magic       INT NOT NULL,
    terminal    TEXT,
    seen_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_heartbeat_seen ON ea_heartbeats (seen_at DESC);
"""
