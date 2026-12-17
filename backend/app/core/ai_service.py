"""AI annotation service.

The AI layer ONLY annotates, scores and explains setups produced by the
deterministic SMC engine. It never creates orders and can never flip a
STANDBY setup to eligible — `annotate()` returns an annotated copy and
the confidence field is explicitly documented as an evidence score,
not a probability of profit.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Optional

from .smc.models import MarketRegime, TradeSetup, ValidationReport


@dataclass
class AIConfig:
    """Secrets live in env/secret store; never in code or frontend."""
    model_name: str = "gpt-4.1"
    api_key_env: str = "OPENAI_API_KEY"   # read from environment only
    max_confidence: float = 0.95


REGIME_WEIGHTS = {
    MarketRegime.BULLISH: 0.25,
    MarketRegime.BEARISH: 0.25,
    MarketRegime.RANGING: 0.05,
    MarketRegime.CHOPPY: 0.0,
}


def evidence_score(setup: TradeSetup, regime: MarketRegime) -> float:
    """Deterministic, measurable evidence weighting (0..1).

    Components: regime alignment, sweep depth vs ATR, body-close margin,
    FVG displacement strength, unmitigated OB, RR quality. This is a
    transparent scoring rubric — NOT a profit probability.
    """
    parts = []
    parts.append(REGIME_WEIGHTS.get(regime, 0.0))
    sweep_depth = getattr(setup.sweep, "sweep_wick", 0.0)
    parts.append(min(sweep_depth / 10.0, 0.15))
    rr_component = min(max(setup.risk_reward - 3.0, 0.0) / 4.0, 0.15)
    parts.append(rr_component)
    parts.append(0.15 if setup.structure_break.kind == "CHoCH" else 0.10)
    parts.append(0.15 if setup.fvg.displacement else 0.0)
    parts.append(0.15 if not setup.order_block.mitigated else 0.0)
    return min(sum(parts), 0.95)


def explain(setup: TradeSetup, regime: str) -> str:
    side = "LONG" if setup.direction.value == "bullish" else "SHORT"
    sweep_side = "buy-side (highs swept)" if setup.sweep.side == "buy_side" \
        else "sell-side (lows swept)"
    return (
        f"{side} {setup.symbol} on {setup.entry_timeframe}, aligned with "
        f"{setup.bias_timeframe} {setup.bias.value} bias. A {sweep_side} liquidity "
        f"sweep printed at {setup.sweep.level:.2f}, followed by a confirmed "
        f"{setup.structure_break.kind} with a candle-body close at "
        f"{setup.structure_break.close_price:.2f}. The displacement leg left a "
        f"fair value gap ({setup.fvg.bottom:.2f}–{setup.fvg.top:.2f}) and an "
        f"order block at {setup.order_block.bottom:.2f}–{setup.order_block.top:.2f}. "
        f"Plan: limit entry {setup.entry:.2f}, stop-loss {setup.stop_loss:.2f} "
        f"(invalidation below/above {setup.invalidation_level:.2f}), target "
        f"{setup.take_profit:.2f}, R:R {setup.risk_reward:.2f}. Regime: {regime}. "
        f"Confidence {setup.confidence:.2f} is an evidence score, not a guaranteed "
        f"probability of profit.")


def reject_reasons(report: ValidationReport) -> list:
    return report.failed or []


def annotate(setup: TradeSetup, regime: MarketRegime,
             cfg: Optional[AIConfig] = None) -> TradeSetup:
    """Return an annotated copy. Status is NEVER upgraded here."""
    out = copy.deepcopy(setup)
    out.confidence = evidence_score(out, regime)
    out.confidence_reasons = [
        f"regime={regime.value}",
        f"sweep_wick={getattr(out.sweep, 'sweep_wick', 0.0):.2f}",
        f"kind={out.structure_break.kind}",
        f"fvg_displacement={out.fvg.displacement}",
        f"ob_mitigated={out.order_block.mitigated}",
        f"rr={out.risk_reward:.2f}",
    ]
    out.rationale = explain(out, regime.value)
    return out
