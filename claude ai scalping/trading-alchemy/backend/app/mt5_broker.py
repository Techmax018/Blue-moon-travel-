"""MetaTrader 5 adapter implementing the Broker protocol.

Requires the `MetaTrader5` package, which runs on Windows with the MT5 terminal installed.
The `mt5` module is injectable, so the request-building and mapping logic can be tested
without a terminal. Those tests exercise the mapping only. They do not prove the adapter
works against a real broker. Validate on a demo account first.

Safety: order placement is disabled unless allow_orders=True is passed explicitly.
The risk engine still has to approve every order upstream.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import List, Optional

from .execution import OrderInfo, PositionInfo
from .models import Candle, Direction, PnlItem
from .risk import InstrumentSpec


class MT5Error(RuntimeError):
    pass


class MT5Broker:
    def __init__(self, mt5_module=None, *, allow_orders: bool = False,
                 deviation_points: int = 20, filling: str = "IOC",
                 basket_start: Optional[datetime] = None):
        if mt5_module is None:
            try:
                import MetaTrader5 as mt5_module  # Windows only
            except ImportError as exc:
                raise MT5Error("MetaTrader5 package not available "
                               "(needs Windows and the MT5 terminal)") from exc
        self.mt5 = mt5_module
        self.allow_orders = allow_orders
        self.deviation = deviation_points
        self.filling = filling
        # Set from persisted state in production so closed-deal P/L covers only this basket.
        self.basket_start = basket_start or datetime.now()

    # ---- connection -------------------------------------------------------
    def connect(self, login: Optional[int] = None, password: Optional[str] = None,
                server: Optional[str] = None, path: Optional[str] = None) -> None:
        ok = self.mt5.initialize(path=path) if path else self.mt5.initialize()
        if not ok:
            raise MT5Error(f"initialize failed: {self.mt5.last_error()}")
        if login is not None and not self.mt5.login(login, password=password, server=server):
            raise MT5Error(f"login failed: {self.mt5.last_error()}")

    def shutdown(self) -> None:
        self.mt5.shutdown()

    # ---- Broker protocol --------------------------------------------------
    def equity(self) -> float:
        info = self.mt5.account_info()
        if info is None:
            raise MT5Error(f"account_info unavailable: {self.mt5.last_error()}")
        return float(info.equity)

    def positions(self, magic: int) -> List[PositionInfo]:
        out = []
        for p in self.mt5.positions_get() or ():
            if p.magic != magic:
                continue
            out.append(PositionInfo(
                ticket=p.ticket, symbol=p.symbol,
                direction=Direction.LONG if p.type == self.mt5.POSITION_TYPE_BUY else Direction.SHORT,
                volume=float(p.volume), open_price=float(p.price_open),
                sl=float(p.sl), tp=float(p.tp), profit=float(p.profit),
                swap=float(p.swap), magic=p.magic, comment=str(getattr(p, "comment", ""))))
        return out

    def pending_orders(self, magic: int) -> List[OrderInfo]:
        out = []
        for o in self.mt5.orders_get() or ():
            if o.magic != magic:
                continue
            if o.type not in (self.mt5.ORDER_TYPE_BUY_LIMIT, self.mt5.ORDER_TYPE_SELL_LIMIT):
                continue
            out.append(OrderInfo(
                ticket=o.ticket, symbol=o.symbol,
                direction=Direction.LONG if o.type == self.mt5.ORDER_TYPE_BUY_LIMIT else Direction.SHORT,
                volume=float(o.volume_current), price=float(o.price_open),
                sl=float(o.sl), tp=float(o.tp), magic=o.magic, comment=o.comment))
        return out

    def place_limit(self, symbol: str, direction: Direction, volume: float, price: float,
                    sl: float, tp: float, magic: int, comment: str) -> int:
        if not self.allow_orders:
            raise MT5Error("order placement disabled (allow_orders=False)")
        tag = comment[:31]
        # Idempotency: an order with this comment already exists, so return it instead of resending.
        for o in self.pending_orders(magic):
            if o.comment[:31] == tag:
                return o.ticket
        for p in self.mt5.positions_get() or ():
            if p.magic == magic and p.comment[:31] == tag:
                return p.ticket
        req = {
            "action": self.mt5.TRADE_ACTION_PENDING,
            "symbol": symbol,
            "volume": self._normalise_volume(symbol, volume),
            "type": self.mt5.ORDER_TYPE_BUY_LIMIT if direction == Direction.LONG else self.mt5.ORDER_TYPE_SELL_LIMIT,
            "price": float(price),
            "sl": float(sl),
            "tp": float(tp),
            "magic": magic,
            "comment": tag,
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self._filling_const(),
        }
        res = self.mt5.order_send(req)
        self._check(res, "place_limit")
        return int(res.order)

    def cancel_order(self, ticket: int) -> bool:
        self._require_orders()
        res = self.mt5.order_send({"action": self.mt5.TRADE_ACTION_REMOVE, "order": ticket})
        return res is not None and res.retcode == self.mt5.TRADE_RETCODE_DONE

    def close_position(self, ticket: int) -> bool:
        self._require_orders()
        matches = self.mt5.positions_get(ticket=ticket) or ()
        if not matches:
            return False
        p = matches[0]
        tick = self.mt5.symbol_info_tick(p.symbol)
        if p.type == self.mt5.POSITION_TYPE_BUY:
            otype, price = self.mt5.ORDER_TYPE_SELL, tick.bid
        else:
            otype, price = self.mt5.ORDER_TYPE_BUY, tick.ask
        req = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": p.symbol,
            "volume": float(p.volume),
            "type": otype,
            "position": ticket,
            "price": float(price),
            "deviation": self.deviation,
            "magic": p.magic,
            "comment": "TA:close",
            "type_filling": self._filling_const(),
        }
        res = self.mt5.order_send(req)
        return res is not None and res.retcode == self.mt5.TRADE_RETCODE_DONE

    def closed_items(self, magic: int) -> List[PnlItem]:
        """Closed-deal components since basket_start. Open-position P/L is NOT included here,
        so nothing is counted twice. Commission and fees come from the deals."""
        deals = self.mt5.history_deals_get(self.basket_start, datetime.now() + timedelta(days=1)) or ()
        out = []
        for d in deals:
            if d.magic != magic:
                continue
            out.append(PnlItem(profit=float(d.profit), swap=float(d.swap),
                               commission=float(d.commission),
                               fee=float(getattr(d, "fee", 0.0))))
        return out

    # ---- market data and specs -------------------------------------------
    def instrument_spec(self, symbol: str) -> InstrumentSpec:
        info = self.mt5.symbol_info(symbol)
        if info is None:
            raise MT5Error(f"unknown symbol {symbol}")
        return InstrumentSpec(symbol, tick_size=float(info.trade_tick_size),
                              tick_value=float(info.trade_tick_value),
                              volume_min=float(info.volume_min), volume_max=float(info.volume_max),
                              volume_step=float(info.volume_step))

    def fetch_candles(self, symbol: str, timeframe, count: int) -> List[Candle]:
        """Recent closed-and-forming bars. Times are broker server time, not UTC."""
        rates = self.mt5.copy_rates_from_pos(symbol, timeframe, 0, count)
        if rates is None:
            raise MT5Error(f"no rates for {symbol}: {self.mt5.last_error()}")
        return [Candle(datetime.fromtimestamp(int(r["time"])), float(r["open"]), float(r["high"]),
                       float(r["low"]), float(r["close"]), float(r["tick_volume"]))
                for r in rates]

    # ---- helpers ----------------------------------------------------------
    def _require_orders(self) -> None:
        if not self.allow_orders:
            raise MT5Error("order management disabled (allow_orders=False)")

    def _check(self, res, what: str) -> None:
        if res is None or res.retcode != self.mt5.TRADE_RETCODE_DONE:
            code = None if res is None else res.retcode
            raise MT5Error(f"{what} rejected: retcode={code} last_error={self.mt5.last_error()}")

    def _normalise_volume(self, symbol: str, volume: float) -> float:
        info = self.mt5.symbol_info(symbol)
        if info is None:
            raise MT5Error(f"unknown symbol {symbol}")
        step = float(info.volume_step)
        vol = min(math.floor(volume / step) * step, float(info.volume_max))
        if vol < float(info.volume_min):
            raise MT5Error(f"volume {volume} below broker minimum {info.volume_min}")
        return round(vol, 8)

    def _filling_const(self):
        return {"FOK": self.mt5.ORDER_FILLING_FOK,
                "IOC": self.mt5.ORDER_FILLING_IOC,
                "RETURN": self.mt5.ORDER_FILLING_RETURN}[self.filling]
