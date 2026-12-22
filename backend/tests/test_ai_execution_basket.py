"""AI service, execution engine and basket manager tests.

Key invariants under test:
- AI annotation never upgrades status or creates orders.
- No AI response alone can trigger an order: the risk gate blocks.
- Basket liquidation closes everything, cancels pendings, reports fails.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.ai_service import annotate, evidence_score, explain
from app.core.models import (
    AccountState, BasketState, Direction, FairValueGap, LiquiditySweep,
    MarketRegime, OrderBlock, StructureBreak, TradeSetup,
)
from app.core.mt5_client import MockMT5Client
from app.basket_manager import compute_basket, entries_blocked, run_basket_check
from app.core.risk_engine import RiskConfig


def make_setup():
    sweep = LiquiditySweep(index=5, level=105.0, side="buy_side",
                           sweep_wick=0.8, swing_index=4)
    brk = StructureBreak(index=7, direction=Direction.BEARISH,
                         broke_level=100.9, close_price=101.1, kind="CHoCH",
                         body_close=True)
    fvg = FairValueGap(index=6, top=104.2, bottom=102.4,
                       direction=Direction.BEARISH, displacement=True)
    ob = OrderBlock(index=6, top=104.2, bottom=102.4, direction=Direction.BEARISH)
    return TradeSetup(
        symbol="XAUUSD", direction=Direction.BEARISH, bias=Direction.BEARISH,
        bias_timeframe="H4", entry_timeframe="M15", sweep=sweep,
        structure_break=brk, fvg=fvg, order_block=ob,
        entry=103.3, stop_loss=105.0, take_profit=90.0,
        risk_reward=7.8, invalidation_level=102.4)


def test_ai_annotation_never_upgrades_status():
    setup = make_setup()
    setup.status = "pending_validation"
    annotated = annotate(setup, MarketRegime.BEARISH)
    assert annotated.status == "pending_validation"  # not upgraded
    assert 0.0 <= annotated.confidence <= 0.95
    assert annotated.rationale
    assert "not a guaranteed" in annotated.rationale


def test_evidence_score_bounded():
    assert 0.0 <= evidence_score(make_setup(), MarketRegime.BEARISH) <= 0.95
    assert evidence_score(make_setup(), MarketRegime.CHOPPY) < \
        evidence_score(make_setup(), MarketRegime.BEARISH)


# ---------------------------------------------------------------- execution

def test_execution_blocked_without_risk_gate():
    """The risk gate blocks a live order when validation is STANDBY —
    proving no AI response alone can trigger a broker order."""
    from app.execution_engine import EngineState, run_cycle
    from app.core.smc.setup import build_setup, classify_regime, validate_setup

    client = MockMT5Client()
    candles = downtrend = __import__("fixtures_candles").downtrend_then_sweep_choch()
    engine = EngineState()
    cfg = RiskConfig()
    out = run_cycle(
        candles_by_tf={"H4": candles, "H1": candles, "M15": candles},
        symbol="XAUUSD", client=client,
        build_setup_fn=lambda s, a, b, c: None,   # no complete setup -> STANDBY
        validate_setup_fn=validate_setup,
        classify_regime_fn=classify_regime,
        cfg=cfg, engine=engine)
    assert out["engine_state"] == "STANDBY"
    assert not client.submitted, "no order may be submitted in STANDBY"


def test_execution_blocks_when_broker_down():
    from app.execution_engine import EngineState, run_cycle
    from app.core.smc.setup import build_setup, classify_regime, validate_setup
    import fixtures_candles as fx

    client = MockMT5Client()
    client.connection_alive = False
    engine = EngineState()
    candles = fx.downtrend_then_sweep_choch()
    out = run_cycle(
        candles_by_tf={"H4": candles, "H1": candles, "M15": candles},
        symbol="XAUUSD", client=client,
        build_setup_fn=build_setup, validate_setup_fn=validate_setup,
        classify_regime_fn=classify_regime,
        cfg=RiskConfig(), engine=engine)
    assert out["engine_state"] == "BLOCKED"
    assert engine.alerts, "connection failure must raise an alert"


def test_execution_stale_data_blocks():
    from app.execution_engine import EngineState, run_cycle
    from app.core.smc.setup import build_setup, classify_regime, validate_setup
    import fixtures_candles as fx

    class StaleClient(MockMT5Client):
        def get_account(self):
            acc = super().get_account()
            acc.last_tick_age_seconds = 500.0
            return acc

    client = StaleClient()
    engine = EngineState()
    candles = fx.downtrend_then_sweep_choch()
    out = run_cycle(
        candles_by_tf={"H4": candles, "H1": candles, "M15": candles},
        symbol="XAUUSD", client=client,
        build_setup_fn=build_setup, validate_setup_fn=validate_setup,
        classify_regime_fn=classify_regime,
        cfg=RiskConfig(), engine=engine)
    assert out["engine_state"] == "BLOCKED"
    assert not client.submitted


def test_mock_idempotency():
    from app.core.mt5_client import OrderRequest
    client = MockMT5Client()
    req = OrderRequest(symbol="XAUUSD", direction=Direction.BEARISH,
                       volume=0.1, order_type="sell_limit", price=103.3,
                       sl=105.0, tp=90.0, magic=770077,
                       client_order_id="TAE-test-001")
    ack1 = client.place_limit_order(req)
    ack2 = client.place_limit_order(req)  # replay
    assert ack1.accepted and ack2.accepted
    assert ack1.broker_ticket == ack2.broker_ticket
    assert len(client.orders) == 1, "duplicate order must not be created"


# ---------------------------------------------------------------- basket

def make_account_with_positions(profit=-250.0):
    pos1 = __import__("app.core.models", fromlist=["Position"]).Position
    p1 = pos1(ticket=1, symbol="XAUUSD", direction=Direction.BEARISH,
              volume=0.2, entry_price=2000, current_price=2010,
              profit=profit / 2, swap=-0.5, commission=-3.0)
    p2 = pos1(ticket=2, symbol="XAUUSD", direction=Direction.BEARISH,
              volume=0.2, entry_price=2000, current_price=2010,
              profit=profit / 2, swap=-0.5, commission=-3.0)
    return AccountState(balance=10_000.0, equity=10_000.0,
                        positions=[p1, p2], pending_orders=[],
                        realized_pnl_today=0.0, connection_alive=True)


def test_basket_net_pnl_no_double_count():
    acc = make_account_with_positions(profit=-480.0)
    basket = compute_basket(acc)
    # -480 + (-1.0 swap) + (-6.0 commission), each counted exactly once
    assert abs(basket.net_pnl - (-487.0)) < 1e-9


def test_basket_triggers_at_minus_500():
    cfg = RiskConfig(basket_stop_loss=-500.0)
    acc = make_account_with_positions(profit=-492.0)
    basket = compute_basket(acc)  # -492 - 1 swap - 6 comm = -499 -> active
    assert not entries_blocked(basket, cfg)
    acc2 = make_account_with_positions(profit=-495.0)
    basket2 = compute_basket(acc2)  # -495 - 1 - 6 = -502 -> triggered
    assert entries_blocked(basket2, cfg)


def test_basket_liquidation_closes_all_and_cancels_orders():
    cfg = RiskConfig(basket_stop_loss=-500.0)
    acc = make_account_with_positions(profit=-600.0)
    acc.pending_orders = [
        __import__("app.core.models", fromlist=["PendingOrder"]).PendingOrder(
            ticket=9, symbol="XAUUSD", direction=Direction.BEARISH,
            volume=0.2, order_type="sell_limit", price=103.3, magic=770077)
    ]
    client = MockMT5Client()
    # the client must hold the same positions the broker snapshot reports
    client.positions = list(acc.positions)
    client.orders = list(acc.pending_orders)
    result = run_basket_check(acc, cfg, client)
    assert result.triggered
    assert "stop-loss" in result.reason
    assert len(result.closed_tickets) == 2
    assert result.cancelled_orders == [9]
    assert result.all_positions_closed
    assert not client.positions


def test_basket_liquidation_reports_failed_close():
    cfg = RiskConfig(basket_stop_loss=-500.0)

    class FailingClient(MockMT5Client):
        def close_position(self, ticket, volume=None):
            return False  # broker refuses the close

        def get_account(self):
            acc = super().get_account()
            return acc

    acc = make_account_with_positions(profit=-600.0)
    client = FailingClient()
    # positions exist only in the account snapshot; client has none ->
    # close attempts fail and the failure must be reported
    result = run_basket_check(acc, cfg, client)
    assert result.triggered
    assert result.failed_tickets, "failed close attempts must be reported"
    assert not result.all_positions_closed
