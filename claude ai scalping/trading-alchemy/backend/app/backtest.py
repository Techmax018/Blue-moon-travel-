"""Event-driven backtester.

Modelling assumptions (all explicit in BacktestConfig):
- Bars are BID prices. Ask = bid + spread. Spread is constant unless you supply your own.
- Buy limits fill when ask (bid low + spread) reaches the entry. Sell limits fill when bid
  high reaches the entry. Gaps fill at the better of the open and the limit price.
- Stops fill at the stop or the open if the bar gaps through, plus adverse slippage.
  Take-profits fill at the target or the open if the bar gaps through.
- Inside one bar, the stop is assumed to be hit before the target (conservative).
- Commission is round-turn per lot, deducted at close.
- Only one position or pending order at a time. Each setup key is placed at most once.
- Higher-timeframe bars are used only once they are complete (no lookahead).
- Strategy and risk checks use the same code as live. Daily-loss uses balance at day start.
- Strategy is evaluated on a rolling window of recent bars, not the full history.

Results are only as good as the data. Do not treat synthetic data results as evidence.
"""
from __future__ import annotations

import statistics
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Sequence, Tuple

from .data import resample_time
from .models import Candle, DecisionStatus, Direction
from .risk import AccountState, InstrumentSpec, RiskConfig, SystemState, authorize
from .strategy import StrategyConfig, evaluate


@dataclass(frozen=True)
class BacktestConfig:
    spread: float = 0.30                # price units (bid to ask)
    commission_per_lot: float = 7.0     # round-turn, account currency
    slippage: float = 0.05              # adverse price units on stop exits
    order_expiry_bars: int = 48         # unfilled pending orders are cancelled after this
    starting_equity: float = 10_000.0
    ltf_minutes: int = 15
    htf_minutes: int = 240
    window_ltf: int = 300               # bars of LTF history given to the strategy
    window_htf: int = 200               # bars of HTF history given to the strategy
    basket_stop_usd: float = -500.0
    risk: RiskConfig = field(default_factory=RiskConfig)
    strategy: StrategyConfig = field(default_factory=StrategyConfig)


@dataclass(frozen=True)
class Trade:
    direction: Direction
    placed_at: datetime
    entry_time: datetime
    entry: float
    stop: float
    target: float
    volume: float
    exit_time: datetime
    exit: float
    pnl: float
    r_multiple: float
    reason: str


@dataclass
class _Pending:
    direction: Direction
    entry: float
    stop: float
    target: float
    volume: float
    placed_at: datetime
    expire_index: int
    risk_amount: float


@dataclass
class _Open:
    direction: Direction
    entry: float
    stop: float
    target: float
    volume: float
    entry_time: datetime
    placed_at: datetime
    risk_amount: float


@dataclass
class BacktestResult:
    trades: List[Trade]
    equity_curve: List[Tuple[datetime, float]]
    outcomes: Dict[str, int]
    blocked_reasons: Dict[str, int]
    metrics: dict
    data_note: str
    standby_reasons: Dict[str, int] = field(default_factory=dict)  # why evaluations did not set up


def _pnl(direction: Direction, entry: float, exit_price: float, volume: float,
         spec: InstrumentSpec, commission_per_lot: float) -> float:
    move = (exit_price - entry) if direction == Direction.LONG else (entry - exit_price)
    return move / spec.tick_size * spec.tick_value * volume - commission_per_lot * volume


def _try_fill(p: _Pending, bar: Candle, spread: float) -> Optional[float]:
    if p.direction == Direction.LONG:
        if bar.low + spread <= p.entry:
            return min(p.entry, bar.open + spread)
    elif bar.high >= p.entry:
        return max(p.entry, bar.open)
    return None


def _check_exit(o: _Open, bar: Candle, spread: float, slippage: float, basket_stop: float,
                spec: InstrumentSpec, commission: float) -> Optional[Tuple[float, str]]:
    if o.direction == Direction.LONG:
        if bar.low <= o.stop:
            return min(o.stop, bar.open) - slippage, "STOP_LOSS"
        if bar.high >= o.target:
            return max(o.target, bar.open), "TAKE_PROFIT"
        worst = bar.low
    else:
        if bar.high + spread >= o.stop:
            return max(o.stop, bar.open + spread) + slippage, "STOP_LOSS"
        if bar.low + spread <= o.target:
            return min(o.target, bar.open + spread), "TAKE_PROFIT"
        worst = bar.high + spread
    if _pnl(o.direction, o.entry, worst, o.volume, spec, commission) <= basket_stop:
        return worst, "BASKET_STOP"
    return None


def _search_entry(i: int, ltf: Sequence[Candle], htf: Sequence[Candle], htf_end: List[datetime],
                  ltf_delta: timedelta, spec: InstrumentSpec, cfg: BacktestConfig,
                  balance: float, day_start: float, system: SystemState,
                  placed_keys: set, blocked: Counter, standby: Counter) -> Optional[_Pending]:
    bar = ltf[i]
    completed_htf = bisect_right(htf_end, bar.time + ltf_delta)   # HTF bars closed by this bar's close
    ltf_w = ltf[max(0, i + 1 - cfg.window_ltf): i + 1]
    htf_w = htf[max(0, completed_htf - cfg.window_htf): completed_htf]
    for direction in (Direction.LONG, Direction.SHORT):
        d = evaluate(spec.symbol, direction, htf_w, ltf_w, cfg.strategy)
        if d.status != DecisionStatus.ELIGIBLE:
            standby[d.reasons[0]] += 1
            continue
        s = d.setup
        acct = AccountState(equity=balance, day_start_equity=day_start, open_positions=0)
        r = authorize(d, acct, system, spec, cfg.risk, placed_keys)
        if not r.approved:
            blocked.update(r.reasons)
            continue
        placed_keys.add(s.key)
        return _Pending(direction, s.entry, s.stop, s.target, r.volume, bar.time,
                        i + cfg.order_expiry_bars, r.risk_amount)
    return None


def summarize(trades: List[Trade], curve: List[Tuple[datetime, float]], start_equity: float) -> dict:
    final = curve[-1][1] if curve else start_equity
    peak, max_dd = start_equity, 0.0
    for _, eq in curve:
        peak = max(peak, eq)
        if peak > 0:
            max_dd = max(max_dd, (peak - eq) / peak)
    m = {
        "trades": len(trades),
        "final_equity": round(final, 2),
        "net_pnl": round(final - start_equity, 2),
        "return_pct": round((final - start_equity) / start_equity * 100, 2),
        "max_drawdown_pct": round(max_dd * 100, 2),
    }
    if trades:
        wins = [t for t in trades if t.pnl > 0]
        losses = [t for t in trades if t.pnl <= 0]
        gross_win = sum(t.pnl for t in wins)
        gross_loss = -sum(t.pnl for t in losses)
        streak = longest = 0
        for t in trades:
            streak = streak + 1 if t.pnl <= 0 else 0
            longest = max(longest, streak)
        m.update({
            "win_rate_pct": round(len(wins) / len(trades) * 100, 2),
            "profit_factor": round(gross_win / gross_loss, 3) if gross_loss > 0 else None,
            "expectancy_r": round(statistics.fmean(t.r_multiple for t in trades), 3),
            "avg_win_r": round(statistics.fmean(t.r_multiple for t in wins), 3) if wins else None,
            "avg_loss_r": round(statistics.fmean(t.r_multiple for t in losses), 3) if losses else None,
            "max_consecutive_losses": longest,
        })
    return m


def run_backtest(ltf: Sequence[Candle], spec: InstrumentSpec, cfg: BacktestConfig = BacktestConfig(),
                 htf: Optional[Sequence[Candle]] = None,
                 data_note: str = "UNSPECIFIED DATA SOURCE") -> BacktestResult:
    ltf = list(ltf)
    htf = list(htf) if htf is not None else resample_time(ltf, cfg.htf_minutes)
    htf_end = [h.time + timedelta(minutes=cfg.htf_minutes) for h in htf]
    ltf_delta = timedelta(minutes=cfg.ltf_minutes)
    system = SystemState(mode="paper", live_trading_enabled=False, kill_switch=False,
                         broker_connected=True, risk_state_verified=True, data_age_s=0.0,
                         ea_heartbeat_ok=True, basket_liquidating=False)

    balance = cfg.starting_equity
    day, day_start = None, balance
    pending: Optional[_Pending] = None
    position: Optional[_Open] = None
    trades: List[Trade] = []
    curve: List[Tuple[datetime, float]] = []
    placed_keys: set = set()
    blocked: Counter = Counter()
    standby: Counter = Counter()
    outcomes: Counter = Counter()

    def close(o: _Open, px: float, when: datetime, reason: str) -> None:
        nonlocal balance
        pnl = _pnl(o.direction, o.entry, px, o.volume, spec, cfg.commission_per_lot)
        balance += pnl
        r = pnl / o.risk_amount if o.risk_amount > 0 else 0.0
        trades.append(Trade(o.direction, o.placed_at, o.entry_time, o.entry, o.stop, o.target,
                            o.volume, when, px, round(pnl, 2), round(r, 3), reason))
        outcomes[reason] += 1

    for i, bar in enumerate(ltf):
        if bar.time.date() != day:
            day, day_start = bar.time.date(), balance

        # 1. pending order: fill or expire
        if pending is not None and position is None:
            fill = _try_fill(pending, bar, cfg.spread)
            if fill is not None:
                position = _Open(pending.direction, fill, pending.stop, pending.target,
                                 pending.volume, bar.time, pending.placed_at, pending.risk_amount)
                pending = None
                outcomes["FILLED"] += 1
            elif i >= pending.expire_index:
                pending = None
                outcomes["EXPIRED"] += 1

        # 2. open position: stop, target, or basket stop within this bar
        if position is not None:
            hit = _check_exit(position, bar, cfg.spread, cfg.slippage, cfg.basket_stop_usd,
                              spec, cfg.commission_per_lot)
            if hit is not None:
                close(position, hit[0], bar.time, hit[1])
                position = None

        # 3. look for a new setup when flat
        if pending is None and position is None and i + 1 >= cfg.strategy.min_ltf_candles:
            pending = _search_entry(i, ltf, htf, htf_end, ltf_delta, spec, cfg, balance,
                                    day_start, system, placed_keys, blocked, standby)

        # 4. mark to market at the bar close (ask for shorts)
        mark = balance
        if position is not None:
            px = bar.close if position.direction == Direction.LONG else bar.close + cfg.spread
            mark += _pnl(position.direction, position.entry, px, position.volume, spec, 0.0)
        curve.append((bar.time, mark))

    if position is not None and ltf:
        last = ltf[-1]
        px = last.close if position.direction == Direction.LONG else last.close + cfg.spread
        close(position, px, last.time, "END_OF_DATA")
        curve[-1] = (last.time, balance)
    if pending is not None:
        outcomes["UNFILLED_AT_END"] += 1

    return BacktestResult(trades, curve, dict(outcomes), dict(blocked),
                          summarize(trades, curve, cfg.starting_equity), data_note,
                          dict(standby))
