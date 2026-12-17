"""MT5 integration behind a clean interface.

The MetaTrader5 Python package is Windows-only, so all tests run
against `MockMT5Client`. The live client wraps `import MetaTrader5`
lazily and never fabricates data: if the terminal is unavailable it
raises, it does not synthesize prices.
"""
from __future__ import annotations

import logging
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional

from .smc.models import (
    AccountState, Candle, Direction, PendingOrder, Position,
)

log = logging.getLogger("mt5")


@dataclass
class OrderRequest:
    """Idempotent order request: `client_order_id` deduplicates retries."""
    symbol: str
    direction: Direction
    volume: float
    order_type: str          # buy_limit | sell_limit
    price: float
    sl: Optional[float]
    tp: Optional[float]
    magic: int
    comment: str = ""
    client_order_id: str = ""

    def __post_init__(self):
        if not self.client_order_id:
            self.client_order_id = f"TAE-{uuid.uuid4().hex[:12]}"


@dataclass
class OrderAck:
    accepted: bool
    broker_ticket: Optional[int]
    retcode: int
    message: str
    client_order_id: str


class MT5Client(ABC):
    """Interface implemented by the live Windows client and the mock."""

    @abstractmethod
    def connect(self) -> bool: ...

    @abstractmethod
    def get_candles(self, symbol: str, timeframe: str, count: int) -> List[Candle]: ...

    @abstractmethod
    def get_account(self) -> AccountState: ...

    @abstractmethod
    def place_limit_order(self, req: OrderRequest) -> OrderAck: ...

    @abstractmethod
    def cancel_order(self, ticket: int) -> bool: ...

    @abstractmethod
    def close_position(self, ticket: int, volume: Optional[float] = None) -> bool: ...

    @abstractmethod
    def heartbeat(self) -> dict: ...


class MockMT5Client(MT5Client):
    """In-memory client for unit tests and the backtester."""

    def __init__(self, initial_balance: float = 10_000.0):
        self.balance = initial_balance
        self.positions: List[Position] = []
        self.orders: List[PendingOrder] = []
        self.submitted: List[OrderRequest] = []
        self._seen_client_ids: set = set()
        self.connection_alive = True
        self._last_ticket = 100_000
        self.closed_positions: List[Position] = []
        self.failed_closes: List[int] = []

    def connect(self) -> bool:
        return self.connection_alive

    def get_candles(self, symbol: str, timeframe: str, count: int) -> List[Candle]:
        return []  # tests inject candles directly into the SMC engine

    def get_account(self) -> AccountState:
        if not self.connection_alive:
            raise RuntimeError("broker connection down")
        return AccountState(
            balance=self.balance, equity=self.balance,
            positions=self.positions, pending_orders=self.orders,
            connection_alive=self.connection_alive)

    def place_limit_order(self, req: OrderRequest) -> OrderAck:
        if not self.connection_alive:
            return OrderAck(False, None, 10004, "no connection", req.client_order_id)
        if req.client_order_id in self._seen_client_ids:
            # idempotent replay: return the original ack, no duplicate order
            dup = next(o for o in self.orders if req.client_order_id in o.comment)
            return OrderAck(True, dup.ticket, 10009, "duplicate ignored", req.client_order_id)
        self._seen_client_ids.add(req.client_order_id)
        self._last_ticket += 1
        self.orders.append(PendingOrder(
            ticket=self._last_ticket, symbol=req.symbol,
            direction=req.direction, volume=req.volume,
            order_type=req.order_type, price=req.price, sl=req.sl,
            tp=req.tp, magic=req.magic,
            comment=f"{req.comment}|{req.client_order_id}"))
        self.submitted.append(req)
        return OrderAck(True, self._last_ticket, 10009, "placed", req.client_order_id)

    def cancel_order(self, ticket: int) -> bool:
        before = len(self.orders)
        self.orders = [o for o in self.orders if o.ticket != ticket]
        return len(self.orders) < before

    def close_position(self, ticket: int, volume: Optional[float] = None) -> bool:
        pos = next((p for p in self.positions if p.ticket == ticket), None)
        if pos is None:
            self.failed_closes.append(ticket)
            return False
        self.positions.remove(pos)
        self.closed_positions.append(pos)
        self.balance += pos.profit + pos.swap + pos.commission
        return True

    def heartbeat(self) -> dict:
        return {"alive": self.connection_alive, "positions": len(self.positions),
                "orders": len(self.orders)}


class LiveMT5Client(MT5Client):
    """Thin wrapper over the real `MetaTrader5` package (Windows only).

    Import happens lazily inside connect(); on any failure we raise —
    we NEVER synthesize balances, prices or P/L.
    """

    def __init__(self, login: int, password_env: str = "MT5_PASSWORD",
                 server_env: str = "MT5_SERVER", terminal_path_env: str = "MT5_PATH"):
        self.login = login
        self.password_env = password_env
        self.server_env = server_env
        self.terminal_path_env = terminal_path_env
        self.mt5 = None

    def connect(self) -> bool:
        import os
        try:
            import MetaTrader5 as mt5  # Windows only
        except ImportError as e:
            raise RuntimeError(
                "MetaTrader5 package unavailable (Windows-only). "
                "Run the EA-based backend on a Windows host.") from e
        import os
        kwargs = dict(login=self.login,
                      password=os.environ[self.password_env],
                      server=os.environ[self.server_env])
        path = os.environ.get(self.terminal_path_env)
        if path:
            kwargs["path"] = path
        if not mt5.initialize(**kwargs):
            raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")
        self.mt5 = mt5
        return True

    def get_candles(self, symbol: str, timeframe: str, count: int) -> List[Candle]:
        if self.mt5 is None:
            raise RuntimeError("not connected")
        tf_map = {"M1": 1, "M5": 5, "M15": 15, "H1": 16385, "H4": 16388}
        rates = self.mt5.copy_rates_from_pos(symbol, tf_map[timeframe], 0, count)
        if rates is None:
            raise RuntimeError(f"no rates for {symbol}: {self.mt5.last_error()}")
        from datetime import datetime
        return [Candle(ts=datetime.utcfromtimestamp(int(r["time"])), open=float(r["open"]),
                       high=float(r["high"]), low=float(r["low"]),
                       close=float(r["close"]), volume=float(r["tick_volume"]))
                for r in rates]

    def get_account(self) -> AccountState:
        if self.mt5 is None:
            raise RuntimeError("not connected")
        acc = self.mt5.account_info()
        if acc is None:
            raise RuntimeError(f"account_info failed: {self.mt5.last_error()}")
        positions = []
        for p in (self.mt5.positions_get() or []):
            positions.append(Position(
                ticket=p.ticket, symbol=p.symbol,
                direction=Direction.BULLISH if p.type == 0 else Direction.BEARISH,
                volume=p.volume, entry_price=p.price_open,
                current_price=p.price_current, profit=p.profit,
                swap=p.swap, commission=0.0, magic=p.magic,
                comment=p.comment, sl=p.sl or None, tp=p.tp or None))
        orders = []
        for o in (self.mt5.orders_get() or []):
            orders.append(PendingOrder(
                ticket=o.ticket, symbol=o.symbol,
                direction=Direction.BULLISH if o.type == 2 else Direction.BEARISH,
                volume=o.volume_current, order_type="buy_limit" if o.type == 2 else "sell_limit",
                price=o.price_open, sl=o.sl or None, tp=o.tp or None,
                magic=o.magic, comment=o.comment))
        return AccountState(balance=acc.balance, equity=acc.equity,
                            currency=acc.currency, positions=positions,
                            pending_orders=orders,
                            connection_alive=True,
                            last_tick_age_seconds=self._tick_age())

    def _tick_age(self) -> Optional[float]:
        import time
        info = self.mt5.symbol_info_tick("XAUUSD") if self.mt5 else None
        if info is None or not info.time:
            return None
        return abs(time.time() - info.time)

    def place_limit_order(self, req: OrderRequest) -> OrderAck:
        if self.mt5 is None:
            raise RuntimeError("not connected")
        type_map = {"buy_limit": 2, "sell_limit": 3}
        request = {
            "action": 5,  # TRADE_ACTION_PENDING
            "symbol": req.symbol, "volume": req.volume,
            "type": type_map[req.order_type], "price": req.price,
            "sl": req.sl or 0.0, "tp": req.tp or 0.0,
            "magic": req.magic,
            "comment": f"{req.comment}|{req.client_order_id}"[:31],
            "type_time": 2,      # ORDER_TIME_SPECIFIED free; use GTC
            "type_filling": 1,
        }
        result = self.mt5.order_send(request)
        if result is None:
            return OrderAck(False, None, -1, f"order_send None: {self.mt5.last_error()}",
                            req.client_order_id)
        return OrderAck(result.retcode == 10009, getattr(result, "order", None),
                        result.retcode, result.comment, req.client_order_id)

    def cancel_order(self, ticket: int) -> bool:
        if self.mt5 is None:
            raise RuntimeError("not connected")
        result = self.mt5.order_send({"action": 8, "order": ticket})
        return bool(result and result.retcode == 10009)

    def close_position(self, ticket: int, volume: Optional[float] = None) -> bool:
        if self.mt5 is None:
            raise RuntimeError("not connected")
        pos = next((p for p in (self.mt5.positions_get() or []) if p.ticket == ticket), None)
        if pos is None:
            return False
        is_buy = pos.type == 0
        request = {
            "action": 1,  # TRADE_ACTION_DEAL
            "symbol": pos.symbol,
            "volume": volume or pos.volume,
            "type": 1 if is_buy else 0,  # opposite side
            "position": ticket,
            "price": self.mt5.symbol_info_tick(pos.symbol).bid if is_buy
                     else self.mt5.symbol_info_tick(pos.symbol).ask,
            "magic": pos.magic, "comment": "TAE-basket-close",
            "type_filling": 1,
        }
        result = self.mt5.order_send(request)
        return bool(result and result.retcode == 10009)

    def heartbeat(self) -> dict:
        if self.mt5 is None:
            return {"alive": False, "reason": "not connected"}
        return {"alive": self.mt5.terminal_info() is not None,
                "terminal": bool(self.mt5.terminal_info()),
                "account": bool(self.mt5.account_info())}
