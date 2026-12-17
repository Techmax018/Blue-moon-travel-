"""Order Block (OB) detection tied to displacement legs.

A bullish order block is the last bearish candle before the bullish
displacement that broke structure; a bearish order block is the last
bullish candle before a bearish displacement. Blocks already fully
traded through by later price action are marked mitigated.
"""
from __future__ import annotations

from typing import List, Optional

from .models import Candle, Direction, OrderBlock, StructureBreak
from .fvg import atr


def find_order_blocks(
    candles: List[Candle],
    breaks: List[StructureBreak],
    displacement_atr_mult: float = 1.2,
    atr_period: int = 14,
) -> List[OrderBlock]:
    """Return the order block associated with each structural break."""
    blocks: List[OrderBlock] = []
    a = atr(candles, atr_period)

    for brk in breaks:
        # walk backwards from the break candle to find the opposing candle
        for j in range(brk.index - 1, max(brk.index - 10, -1), -1):
            c = candles[j]
            if brk.direction == Direction.BULLISH and not c.is_bullish:
                ob = OrderBlock(
                    index=j, top=max(c.open, c.close), bottom=min(c.open, c.close),
                    direction=Direction.BULLISH)
                ob.displacement_body = candles[brk.index].body >= displacement_atr_mult * a \
                    if a > 0 else False
                ob.mitigate_from = brk.index + 1
                blocks.append(ob)
                break
            if brk.direction == Direction.BEARISH and c.is_bullish:
                ob = OrderBlock(
                    index=j, top=max(c.open, c.close), bottom=min(c.open, c.close),
                    direction=Direction.BEARISH)
                ob.displacement_body = candles[brk.index].body >= displacement_atr_mult * a \
                    if a > 0 else False
                ob.mitigate_from = brk.index + 1
                blocks.append(ob)
                break
    _mark_mitigated(blocks, candles)
    return blocks


def _mark_mitigated(blocks: List[OrderBlock], candles: List[Candle]) -> None:
    """A block is mitigated only by price action AFTER the displacement
    that created it — the displacement leg itself passing through is not
    mitigation."""
    for ob in blocks:
        start = getattr(ob, "mitigate_from", ob.index + 1)
        for c in candles[start:]:
            if ob.direction == Direction.BULLISH and c.low < ob.bottom:
                ob.mitigated = True
                break
            if ob.direction == Direction.BEARISH and c.high > ob.top:
                ob.mitigated = True
                break


def ob_for_break(
    blocks: List[OrderBlock], brk_index: int, direction: Direction
) -> Optional[OrderBlock]:
    for ob in blocks:
        if ob.direction == direction and ob.index < brk_index and not ob.mitigated:
            return ob
    return None
