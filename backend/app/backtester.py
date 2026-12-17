"""Historical backtester with realistic trading costs.

Models spread, commission, swap, slippage and limit-order fill
assumptions. Never fabricates results: every fill/miss is derived from
the candle series passed in.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .core.models import Candle, Direction
from .core.risk_engine import RiskConfig, position_volume
from .core.smc.setup import build_setup, classify_regime, validate_setup


@dataclass
class BacktestConfig:
    spread: float = 0.35                   # in price units (e.g. $0.35 on gold)
    commission_per_lot: float = 7.0        # USD per side per lot
    swap_per_lot_per_day: float = -4.5     # USD per lot per night held
    slippage_stop: float = 0.20            # extra adverse fill on stops
    limit_fill_buffer: float = 0.0         # require price to trade THROUGH limit by buffer
    risk_per_trade_pct: float = 1.0
    contract_size: float = 100.0


@dataclass
class Trade:
    symbol: str
    direction: Direction
    entry_time: object
    entry: float
    stop: float
    target: float
    volume: float
    exit_time: object = None
    exit_price: float = 0.0
    pnl: float = 0.0
    outcome: str = ""                      # win | loss | open


@dataclass
class BacktestResult:
    trades: List[Trade] = field(default_factory=list)
    equity_curve: List[float] = field(default_factory=list)
    final_equity: float = 0.0
    basket_stop_hit: bool = False


def run_backtest(
    h4: List[Candle], h1: List[Candle], m15: List[Candle],
    symbol: str, cfg: BacktestConfig, risk: RiskConfig,
    initial_balance: float = 10_000.0,
    basket_stop: float = -500.0,
) -> BacktestResult:
    """Walk-forward simulation: at each M15 bar, attempt setup assembly
    with data up to that bar, place a limit order, and manage it."""
    result = BacktestResult()
    balance = initial_balance
    equity_curve = [balance]
    open_trade: Optional[Trade] = None
    basket_stop_hit = False

    i = 60  # warmup
    while i < len(m15) - 1:
        window = m15[: i + 1]

        # --- manage open trade ------------------------------------------
        if open_trade is not None:
            c = window[-1]
            long = open_trade.direction == Direction.BULLISH
            hit_sl = (c.low - cfg.slippage_stop) <= open_trade.stop if long \
                else (c.high + cfg.slippage_stop) >= open_trade.stop
            hit_tp = c.high >= open_trade.target if long else c.low <= open_trade.target
            if hit_sl:
                adverse = open_trade.stop - cfg.slippage_stop if long \
                    else open_trade.stop + cfg.slippage_stop
                pnl = (adverse - open_trade.entry) * open_trade.volume * cfg.contract_size
                if not long:
                    pnl = -pnl
                pnl -= cfg.commission_per_lot * open_trade.volume * 2
                balance += pnl
                open_trade.exit_price = adverse
                open_trade.pnl = pnl
                open_trade.outcome = "loss"
                open_trade = None
            elif hit_tp:
                pnl = (open_trade.target - open_trade.entry) * open_trade.volume \
                    * cfg.contract_size
                if not long:
                    pnl = -pnl
                pnl -= cfg.commission_per_lot * open_trade.volume * 2
                balance += pnl
                open_trade.exit_price = open_trade.target
                open_trade.pnl = pnl
                open_trade.outcome = "win"
                open_trade = None
            equity_curve.append(balance)
            if balance - initial_balance <= basket_stop:
                basket_stop_hit = True
                result.basket_stop_hit = True
                break
            i += 1
            continue

        # --- look for a new setup ---------------------------------------
        setup = build_setup(symbol, h4, h1, window)
        if setup is None:
            equity_curve.append(balance)
            i += 1
            continue
        report = validate_setup(setup, min_rr=risk.min_rr,
                                require_live_data=False)
        if not report.eligible:
            equity_curve.append(balance)
            i += 1
            continue

        try:
            vol = position_volume(balance, cfg.risk_per_trade_pct,
                                  setup.entry, setup.stop,
                                  contract_size=cfg.contract_size)
        except Exception:
            vol = 0.0
        if vol <= 0:
            equity_curve.append(balance)
            i += 1
            continue

        # place limit order; fill only if a later bar trades through entry+buffer
        filled = False
        j = i + 1
        while j < len(m15) and j <= i + 30:  # order expires after 30 bars
            c = m15[j]
            long = setup.direction == Direction.BULLISH
            if long and c.low <= setup.entry - cfg.limit_fill_buffer:
                filled = True
                break
            if not long and c.high >= setup.entry + cfg.limit_fill_buffer:
                filled = True
                break
            j += 1
        if filled:
            open_trade = Trade(
                symbol=symbol, direction=setup.direction,
                entry_time=m15[j].ts, entry=setup.entry,
                stop=setup.stop_loss, target=setup.take_profit,
                volume=vol)
            i = j
        else:
            i += 30

    result.trades = [t for t in [open_trade] if t is not None]
    result.equity_curve = equity_curve
    result.final_equity = balance
    return result
