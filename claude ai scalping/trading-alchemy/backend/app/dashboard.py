"""Standalone operator dashboard and trusted monitoring-data contract."""
from __future__ import annotations

import logging
import math
import os
import secrets
import time
from typing import Literal

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)
router = APIRouter(tags=["dashboard"])
_last_provider_error: str | None = None


class PlanMonitor(BaseModel):
    status: str = "UNAVAILABLE"
    active_signals: int | None = Field(default=None, ge=0)
    target_levels: list[float] = Field(default_factory=list)
    tranche_status: str | None = None
    setup_state: str | None = None
    retest_zone: tuple[float, float] | None = None
    execution_status: str | None = None


class TrancheMonitor(BaseModel):
    tranche_index: int = Field(ge=1, le=5)
    strategy_plan: str
    symbol: str
    action: Literal["BUY", "SELL"]
    volume: float = Field(ge=0, allow_inf_nan=False)
    entry_price: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    pnl_usd: float | None = Field(default=None, allow_inf_nan=False)
    status: Literal["FILLED", "PENDING"]


class DashboardSnapshot(BaseModel):
    available: bool = False
    source_status: str = "MT5 monitoring bridge is not configured"
    floating_pnl_usd: float | None = Field(default=None, allow_inf_nan=False)
    entry_block: bool | None = None
    ea_heartbeat_age_seconds: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    equity_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    margin_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    plan_1: PlanMonitor = Field(default_factory=PlanMonitor)
    plan_2: PlanMonitor = Field(default_factory=PlanMonitor)
    tranches: list[TrancheMonitor] = Field(default_factory=list, max_length=5)


def configure_dashboard_provider(app, provider) -> None:
    """Configure a server-owned provider that reads live terminal/account state."""
    app.state.ta_dashboard_provider = provider


def _bridge_max_age_seconds() -> float:
    try:
        value = float(os.environ.get("TA_MT5_BRIDGE_MAX_AGE_SECONDS", "10"))
    except ValueError:
        logger.error("TA_MT5_BRIDGE_MAX_AGE_SECONDS must be numeric")
        return 10.0
    return value if math.isfinite(value) and value > 0 else 10.0


def _get_bridge_snapshot(app) -> DashboardSnapshot | None:
    data = getattr(app.state, "ta_mt5_bridge_snapshot", None)
    received_at = getattr(app.state, "ta_mt5_bridge_received_at", None)
    if data is None or received_at is None:
        return None
    if time.monotonic() - received_at > _bridge_max_age_seconds():
        return DashboardSnapshot(source_status="MT5 bridge data is stale; live values unavailable")
    try:
        snapshot = DashboardSnapshot.model_validate(data)
    except Exception as exc:
        logger.warning("Cached MT5 bridge snapshot is invalid: %s", exc)
        return DashboardSnapshot(source_status="MT5 bridge data is invalid; live values unavailable")
    if snapshot.ea_heartbeat_age_seconds is not None:
        age = snapshot.ea_heartbeat_age_seconds + max(0.0, time.monotonic() - received_at)
        if age > _bridge_max_age_seconds():
            return DashboardSnapshot(source_status="BasketGuard heartbeat is stale; live values unavailable")
        snapshot = snapshot.model_copy(update={"ea_heartbeat_age_seconds": age})
    return snapshot


@router.post("/bridge/mt5/snapshot", include_in_schema=False)
def receive_mt5_snapshot(
    snapshot: DashboardSnapshot,
    request: Request,
    bridge_token: str | None = Header(default=None, alias="X-TA-Bridge-Token"),
) -> dict[str, str]:
    expected_token = os.environ.get("TA_MT5_BRIDGE_TOKEN", "")
    if len(expected_token) < 32:
        raise HTTPException(status_code=503, detail="MT5 dashboard bridge is not configured")
    if bridge_token is None or not secrets.compare_digest(bridge_token, expected_token):
        raise HTTPException(status_code=401, detail="Invalid or missing MT5 bridge token")
    source_status = snapshot.source_status
    if not source_status or source_status == "MT5 monitoring bridge is not configured":
        source_status = "MT5 bridge connected"
    app_snapshot = snapshot.model_copy(update={"available": True, "source_status": source_status})
    request.app.state.ta_mt5_bridge_snapshot = app_snapshot.model_dump()
    request.app.state.ta_mt5_bridge_received_at = time.monotonic()
    return {"status": "accepted"}


def get_dashboard_snapshot(app) -> dict:
    global _last_provider_error
    bridge_snapshot = _get_bridge_snapshot(app)
    if bridge_snapshot is not None:
        return bridge_snapshot.model_dump()

    provider = getattr(app.state, "ta_dashboard_provider", None)
    if provider is None:
        _last_provider_error = None
        return DashboardSnapshot().model_dump()
    if not callable(provider):
        if _last_provider_error != "not-callable":
            logger.warning("Dashboard monitor provider is configured but is not callable")
        _last_provider_error = "not-callable"
        return DashboardSnapshot(
            source_status="Dashboard monitoring provider is invalid; live values unavailable"
        ).model_dump()
    try:
        snapshot = DashboardSnapshot.model_validate(provider())
    except Exception as exc:
        error_signature = f"{type(exc).__name__}: {exc}"
        if _last_provider_error != error_signature:
            logger.warning("Dashboard monitor provider failed; live values unavailable: %s", exc)
        _last_provider_error = error_signature
        return DashboardSnapshot(
            source_status="Live monitoring provider failed; values unavailable"
        ).model_dump()
    _last_provider_error = None
    return snapshot.model_dump()


@router.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
def dashboard() -> HTMLResponse:
    return HTMLResponse(DASHBOARD_HTML)


DASHBOARD_HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="dark">
  <title>Trading Alchemy | Operations</title>
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%230b0f19'/%3E%3Cpath d='M32 8 52 46H12L32 8Zm0 17-9 17h18L32 25Z' fill='%23e8c76a'/%3E%3C/svg%3E">
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    :root { color-scheme: dark; }
    body { background: #0b0f19; color: #e5e7eb; }
    .panel { background: #111827; border: 1px solid #263246; }
    .gold { color: #e8c76a; }
    .muted { color: #94a3b8; }
    .pill { border: 1px solid #334155; border-radius: 9999px; padding: .2rem .65rem; }
    button:disabled { opacity: .45; cursor: not-allowed; }
  </style>
</head>
<body class="min-h-screen">
  <main class="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
    <header class="mb-6 flex flex-col gap-4 border-b border-slate-800 pb-5 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <div class="text-xs font-semibold uppercase tracking-[.28em] text-cyan-400">Operations console</div>
        <h1 class="mt-1 text-2xl font-semibold tracking-tight text-white sm:text-3xl">Trading <span class="gold">Alchemy</span></h1>
        <p class="mt-1 text-sm muted">Monitor only · Orders remain governed by strategy and risk authorization</p>
      </div>
      <div class="flex flex-wrap items-center gap-3">
        <span id="connection-badge" class="pill text-sm text-slate-300">CONNECTING</span>
        <span class="pill text-sm text-slate-300">EA heartbeat <strong id="heartbeat" class="ml-1 text-cyan-300">Unavailable</strong></span>
      </div>
    </header>

    <section class="panel mb-5 rounded-xl p-4 sm:p-5" aria-label="API access">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-end">
        <label class="flex-1 text-sm text-slate-300" for="api-token">Backend bearer token
          <input id="api-token" type="password" autocomplete="off" spellcheck="false"
            placeholder="Enter TA_API_TOKEN (kept in memory only)"
            class="mt-1 block w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white outline-none focus:border-cyan-400">
        </label>
        <button id="connect-button" class="rounded-lg bg-cyan-500 px-4 py-2 font-semibold text-slate-950 hover:bg-cyan-400">Connect</button>
        <span class="text-xs muted">Token is not stored in browser storage.</span>
      </div>
      <p id="connection-note" class="mt-2 text-sm muted">Monitoring values remain unavailable until a trusted MT5 data provider is configured.</p>
    </section>

    <section class="grid gap-4 lg:grid-cols-[1.15fr_.85fr]" aria-label="Basket and risk">
      <article class="panel rounded-xl p-5">
        <div class="flex items-start justify-between gap-3">
          <div>
            <p class="text-sm muted">Aggregate floating P/L</p>
            <p id="floating-pnl" class="mt-2 text-4xl font-semibold tabular-nums text-slate-500">Unavailable</p>
          </div>
          <span id="entry-badge" class="pill text-sm text-slate-400">ENTRY STATUS UNKNOWN</span>
        </div>
        <div class="mt-6">
          <div class="mb-2 flex justify-between text-sm">
            <span class="muted">BasketGuard loss-trigger progress</span>
            <span id="risk-progress-label" class="gold">Unavailable / -$500</span>
          </div>
          <div class="h-3 overflow-hidden rounded-full bg-slate-800">
            <div id="risk-progress" class="h-full w-0 rounded-full bg-emerald-400 transition-all duration-300"></div>
          </div>
          <p class="mt-2 text-xs muted">-$500 is a liquidation trigger, not a guaranteed maximum loss. Gaps and slippage can exceed it.</p>
        </div>
        <div id="block-banner" class="mt-4 hidden rounded-lg border border-red-500/40 bg-red-950/50 p-3 text-sm text-red-200">
          TA_ENTRY_BLOCK is set. BasketGuard is blocking new entries.
        </div>
        <div class="mt-5 grid grid-cols-2 gap-3 text-sm">
          <div class="rounded-lg bg-slate-950/60 p-3"><span class="block muted">Equity</span><strong id="equity" class="mt-1 block">Unavailable</strong></div>
          <div class="rounded-lg bg-slate-950/60 p-3"><span class="block muted">Margin</span><strong id="margin" class="mt-1 block">Unavailable</strong></div>
        </div>
      </article>

      <article class="panel rounded-xl p-5">
        <div class="flex items-start justify-between gap-3">
          <div>
            <h2 class="font-semibold text-white">Emergency safety control</h2>
            <p class="mt-1 text-sm muted">Blocks new entries through the backend kill switch.</p>
          </div>
          <span id="kill-status" class="pill text-xs text-slate-400">UNKNOWN</span>
        </div>
        <button id="kill-button" disabled class="mt-5 w-full rounded-lg border border-red-500/60 bg-red-950/60 px-4 py-3 font-semibold text-red-200 hover:bg-red-900 disabled:hover:bg-red-950/60">
          Engage kill switch
        </button>
        <p class="mt-2 text-xs muted">This control does not liquidate positions. Use MT5/BasketGuard procedures for liquidation.</p>
        <p id="action-message" role="status" class="mt-3 min-h-5 text-sm"></p>
      </article>
    </section>

    <section class="mt-5 grid gap-4 md:grid-cols-2" aria-label="Independent strategy modules">
      <article class="panel rounded-xl p-5">
        <div class="flex items-center justify-between">
          <div><p class="text-xs uppercase tracking-widest text-cyan-400">Plan 1</p><h2 class="mt-1 font-semibold text-white">Fib Golden Zone + FVG</h2></div>
          <span id="plan-1-status" class="pill text-xs text-slate-400">UNAVAILABLE</span>
        </div>
        <p class="mt-3 text-sm muted">Retracement zone 0.618–0.786 · Fair Value Gap confluence</p>
        <div class="mt-4 grid grid-cols-2 gap-3 text-sm">
          <div><span class="block muted">Active signals</span><strong id="plan-1-signals">Unavailable</strong></div>
          <div><span class="block muted">Tranche status</span><strong id="plan-1-tranches">Unavailable</strong></div>
        </div>
        <div class="mt-3"><span class="block text-sm muted">Target levels</span><strong id="plan-1-targets" class="gold">Unavailable</strong></div>
      </article>
      <article class="panel rounded-xl p-5">
        <div class="flex items-center justify-between">
          <div><p class="text-xs uppercase tracking-widest text-cyan-400">Plan 2</p><h2 class="mt-1 font-semibold text-white">SMC Structure &amp; Retest</h2></div>
          <span id="plan-2-status" class="pill text-xs text-slate-400">UNAVAILABLE</span>
        </div>
        <p class="mt-3 text-sm muted">Market Structure Shift / CHoCH · Order Block retest</p>
        <div class="mt-4 grid grid-cols-2 gap-3 text-sm">
          <div><span class="block muted">Setup state</span><strong id="plan-2-setup">Unavailable</strong></div>
          <div><span class="block muted">Execution status</span><strong id="plan-2-execution">Unavailable</strong></div>
        </div>
        <div class="mt-3"><span class="block text-sm muted">Retest zone</span><strong id="plan-2-zone" class="gold">Unavailable</strong></div>
      </article>
    </section>

    <section class="panel mt-5 overflow-hidden rounded-xl">
      <div class="flex items-center justify-between border-b border-slate-800 px-5 py-4">
        <div><h2 class="font-semibold text-white">Active scalp tranches</h2><p class="mt-1 text-xs muted">Up to five · filled and pending</p></div>
        <span id="tranche-count" class="pill text-xs text-slate-400">0 / 5</span>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full min-w-[760px] text-left text-sm">
          <thead class="bg-slate-950/60 text-xs uppercase tracking-wide muted">
            <tr><th class="px-4 py-3">Tranche #</th><th class="px-4 py-3">Strategy Plan</th><th class="px-4 py-3">Symbol</th><th class="px-4 py-3">Action</th><th class="px-4 py-3">Volume (Lots)</th><th class="px-4 py-3">Entry Price</th><th class="px-4 py-3">P/L</th><th class="px-4 py-3">Status</th></tr>
          </thead>
          <tbody id="tranche-rows"><tr><td colspan="8" class="px-4 py-8 text-center muted">No live tranche feed configured.</td></tr></tbody>
        </table>
      </div>
    </section>
    <footer class="py-5 text-center text-xs muted">Trading Alchemy · AI analysis does not override deterministic strategy, risk authorization, or EA protection.</footer>
  </main>

  <script>
    (() => {
      const $ = (id) => document.getElementById(id);
      let token = "";
      let pollTimer = null;
      let heartbeatAgeAtFetch = null;
      let heartbeatFetchedAt = 0;
      const money = (value) => Number.isFinite(value)
        ? new Intl.NumberFormat("en-US", {style:"currency", currency:"USD"}).format(value)
        : "Unavailable";
      const price = (value) => Number.isFinite(value)
        ? new Intl.NumberFormat("en-US", {minimumFractionDigits:2, maximumFractionDigits:5}).format(value)
        : "Unavailable";
      const setText = (id, value) => { $(id).textContent = value; };
      const planName = (value) => value === "PLAN_1_FIB_FVG" ? "Plan 1 · Fib/FVG"
        : value === "PLAN_2_SMC_RETEST" ? "Plan 2 · SMC Retest" : (value || "—");

      function setConnection(online, note) {
        const badge = $("connection-badge");
        badge.textContent = online ? "ONLINE" : "OFFLINE";
        badge.className = "pill text-sm " + (online ? "border-emerald-500/50 text-emerald-300" : "border-red-500/50 text-red-300");
        if (note) setText("connection-note", note);
      }

      function renderPlan(prefix, plan) {
        if (!plan) return;
        setText(prefix + "-status", plan.status || "UNAVAILABLE");
        if (prefix === "plan-1") {
          setText("plan-1-signals", Number.isInteger(plan.active_signals) ? String(plan.active_signals) : "Unavailable");
          setText("plan-1-tranches", plan.tranche_status || "Unavailable");
          setText("plan-1-targets", Array.isArray(plan.target_levels) && plan.target_levels.length
            ? plan.target_levels.map(price).join(" · ") : "Unavailable");
        } else {
          setText("plan-2-setup", plan.setup_state || "Unavailable");
          setText("plan-2-execution", plan.execution_status || "Unavailable");
          setText("plan-2-zone", Array.isArray(plan.retest_zone)
            ? plan.retest_zone.map(price).join(" – ") : "Unavailable");
        }
      }

      function renderTranches(items) {
        const rows = $("tranche-rows");
        rows.replaceChildren();
        const tranches = Array.isArray(items) ? items.slice(0, 5) : [];
        setText("tranche-count", tranches.length + " / 5");
        if (!tranches.length) {
          const row = document.createElement("tr");
          const cell = document.createElement("td");
          cell.colSpan = 8;
          cell.className = "px-4 py-8 text-center muted";
          cell.textContent = "No active tranches reported by the live monitoring provider.";
          row.appendChild(cell);
          rows.appendChild(row);
          return;
        }
        for (const item of tranches) {
          const row = document.createElement("tr");
          row.className = "border-t border-slate-800";
          const values = [
            item.tranche_index,
            planName(item.strategy_plan),
            item.symbol || "—",
            item.action || "—",
            Number.isFinite(item.volume) ? item.volume.toFixed(2) : "—",
            price(item.entry_price),
            money(item.pnl_usd),
            item.status || "—"
          ];
          for (let index = 0; index < values.length; index++) {
            const cell = document.createElement("td");
            cell.className = "px-4 py-3 " + (index === 5 ? "gold " : "") +
              (index === 6 && Number.isFinite(item.pnl_usd) ? (item.pnl_usd >= 0 ? "text-emerald-300" : "text-red-300") : "");
            cell.textContent = String(values[index]);
            row.appendChild(cell);
          }
          rows.appendChild(row);
        }
      }

      function renderState(state) {
        const data = state.monitoring || {};
        const pnl = data.floating_pnl_usd;
        setText("floating-pnl", money(pnl));
        $("floating-pnl").className = "mt-2 text-4xl font-semibold tabular-nums " +
          (Number.isFinite(pnl) ? (pnl >= 0 ? "text-emerald-300" : "text-red-300") : "text-slate-500");
        setText("equity", money(data.equity_usd));
        setText("margin", money(data.margin_usd));

        const blocked = data.entry_block;
        const entry = $("entry-badge");
        if (blocked === true) {
          entry.textContent = "TA_ENTRY_BLOCK";
          entry.className = "pill text-sm border-red-500/50 text-red-300";
          $("block-banner").classList.remove("hidden");
        } else if (blocked === false) {
          entry.textContent = "ACTIVE";
          entry.className = "pill text-sm border-emerald-500/50 text-emerald-300";
          $("block-banner").classList.add("hidden");
        } else {
          entry.textContent = "ENTRY STATUS UNKNOWN";
          entry.className = "pill text-sm text-slate-400";
          $("block-banner").classList.add("hidden");
        }

        const progress = Number.isFinite(pnl) ? Math.min(100, Math.max(0, -pnl / 500 * 100)) : null;
        $("risk-progress").style.width = progress === null ? "0%" : progress + "%";
        $("risk-progress").className = "h-full rounded-full transition-all duration-300 " +
          (progress !== null && progress >= 80 ? "bg-red-400" : progress !== null && progress >= 50 ? "bg-amber-300" : "bg-emerald-400");
        setText("risk-progress-label", progress === null ? "Unavailable / -$500" : progress.toFixed(1) + "% / -$500");

        const age = data.ea_heartbeat_age_seconds;
        heartbeatAgeAtFetch = Number.isFinite(age) ? age : null;
        heartbeatFetchedAt = Date.now();
        setText("kill-status", state.kill_switch === true ? "ENGAGED" : state.kill_switch === false ? "DISENGAGED" : "UNKNOWN");
        $("kill-button").disabled = !token || state.kill_switch === true;
        $("kill-button").textContent = state.kill_switch === true ? "Kill switch engaged" : "Engage kill switch";

        renderPlan("plan-1", data.plan_1);
        renderPlan("plan-2", data.plan_2);
        renderTranches(data.tranches);
        if (data.available !== true) {
          setText("connection-note", data.source_status || "Live monitoring provider is not configured; values are intentionally unavailable.");
        } else {
          setText("connection-note", data.source_status || "Live monitoring provider connected.");
        }
      }

      async function poll() {
        if (!token) return;
        try {
          const healthResponse = await fetch("/health", {cache:"no-store"});
          if (!healthResponse.ok) throw new Error("Health check returned HTTP " + healthResponse.status);
          const health = await healthResponse.json();
          if (health.status !== "ok") throw new Error("Backend health check failed.");
          setConnection(true, null);

          const stateResponse = await fetch("/state", {cache:"no-store", headers:{Authorization:"Bearer " + token}});
          if (!stateResponse.ok) {
            if (stateResponse.status === 503) {
              if (pollTimer) clearInterval(pollTimer);
              pollTimer = null;
              setConnection(true, "Backend is online, but API authentication is not configured. Set TA_API_TOKEN on the server, then reconnect.");
              $("kill-button").disabled = true;
              return;
            }
            if (stateResponse.status === 401) {
              token = "";
              $("kill-button").disabled = true;
              if (pollTimer) clearInterval(pollTimer);
              pollTimer = null;
            }
            setText("connection-note", stateResponse.status === 401
              ? "Backend is online, but the bearer token was rejected. Enter a valid token."
              : "Backend is online, but monitoring data could not be loaded (HTTP " + stateResponse.status + ").");
            return;
          }
          const state = await stateResponse.json();
          renderState(state);
        } catch (error) {
          if (pollTimer) clearInterval(pollTimer);
          pollTimer = null;
          const detail = error instanceof Error ? error.message : "Unable to reach backend.";
          setConnection(false, detail + " Reconnect after the backend is available.");
          $("kill-button").disabled = true;
        }
      }

      $("connect-button").addEventListener("click", () => {
        token = $("api-token").value.trim();
        $("action-message").textContent = "";
        if (!token) {
          setConnection(false, "Enter the backend bearer token to access protected monitoring endpoints.");
          return;
        }
        if (pollTimer) clearInterval(pollTimer);
        poll();
        pollTimer = setInterval(poll, 2000);
      });

      $("kill-button").addEventListener("click", async () => {
        if (!token || !window.confirm("Engage the kill switch? This blocks new entries but does not close existing positions.")) return;
        $("kill-button").disabled = true;
        try {
          const response = await fetch("/kill-switch", {
            method:"POST",
            headers:{"Authorization":"Bearer " + token, "Content-Type":"application/json"},
            body:JSON.stringify({enabled:true})
          });
          if (!response.ok) throw new Error(response.status === 401 ? "Token rejected." : "Kill switch request failed (HTTP " + response.status + ").");
          const state = await response.json();
          renderState({...state, monitoring:state.monitoring || {}});
          setText("action-message", "Kill switch engaged. Existing positions were not liquidated.");
          $("action-message").className = "mt-3 min-h-5 text-sm text-amber-300";
        } catch (error) {
          setText("action-message", error instanceof Error ? error.message : "Kill switch request failed.");
          $("action-message").className = "mt-3 min-h-5 text-sm text-red-300";
          $("kill-button").disabled = !token;
        }
      });

      setInterval(() => {
        if (heartbeatAgeAtFetch === null) {
          setText("heartbeat", "Unavailable");
          return;
        }
        const age = heartbeatAgeAtFetch + Math.max(0, (Date.now() - heartbeatFetchedAt) / 1000);
        setText("heartbeat", Math.floor(age) + "s ago");
      }, 1000);
    })();
  </script>
</body>
</html>"""
