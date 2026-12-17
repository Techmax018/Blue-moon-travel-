"""Pipeline: strategy -> risk authorization -> idempotent execution.
No stage can be skipped. Only an ELIGIBLE decision that the risk engine approves reaches the broker."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .basket import BasketAction, BasketConfig, basket_net_pnl, decide_basket_action, liquidate
from .execution import Broker, ExecutionGateway
from .models import Candle, Decision, DecisionStatus, Direction, PnlItem
from .risk import AccountState, InstrumentSpec, RiskConfig, RiskDecision, SystemState, authorize
from .strategy import StrategyConfig, evaluate


@dataclass(frozen=True)
class CycleResult:
    decision: Decision
    risk: Optional[RiskDecision]
    ticket: Optional[int]


def run_cycle(symbol: str, direction: Direction, htf: List[Candle], ltf: List[Candle], *,
              broker: Broker, gateway: ExecutionGateway, spec: InstrumentSpec,
              risk_cfg: RiskConfig, strat_cfg: StrategyConfig, system: SystemState,
              day_start_equity: float, open_risk_pct: float = 0.0) -> CycleResult:
    decision = evaluate(symbol, direction, htf, ltf, strat_cfg)
    gateway.log("decision", status=decision.status.value, reasons=list(decision.reasons),
                bias=decision.bias.value, symbol=symbol)
    if decision.status != DecisionStatus.ELIGIBLE:
        return CycleResult(decision, None, None)

    account = AccountState(
        equity=broker.equity(),
        day_start_equity=day_start_equity,
        open_positions=len(broker.positions(gateway.magic)) + len(broker.pending_orders(gateway.magic)),
        open_risk_pct=open_risk_pct,
    )
    risk = authorize(decision, account, system, spec, risk_cfg, gateway.submitted.keys())
    if not risk.approved:
        gateway.log("risk_rejected", key=decision.setup.key, reasons=list(risk.reasons))
        return CycleResult(decision, risk, None)

    ticket = gateway.submit(decision, risk.volume)
    return CycleResult(decision, risk, ticket)


def basket_cycle(broker: Broker, gateway: ExecutionGateway, cfg: BasketConfig):
    """Evaluate the basket and liquidate when a threshold triggers. Returns (action, net, report)."""
    magic = gateway.magic
    open_items = []
    for p in broker.positions(magic):
        open_items.append(PnlItem(profit=p.profit, swap=p.swap))
    net = basket_net_pnl(open_items, broker.closed_items(magic))
    action = decide_basket_action(net, cfg)
    report = None
    if action != BasketAction.HOLD:
        gateway.log("basket_liquidation", action=action.value, net=round(net, 2))
        report = liquidate(broker, magic)
        gateway.log("basket_liquidation_result", flat=report.flat, attempts=report.attempts,
                    failed=report.failed_closes)
    return action, net, report
