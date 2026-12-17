import { useEffect, useRef } from 'react'

interface Candle {
  ts: number
  open: number
  high: number
  low: number
  close: number
}

interface TerminalPayload {
  symbol: string
  candles: Candle[]
  overlays?: {
    sweeps?: { index: number; level: number; side: string }[]
    fvgs?: { index: number; top: number; bottom: number; direction: string }[]
    order_blocks?: { index: number; top: number; bottom: number; direction: string }[]
    levels?: { entry: number; sl: number; tp: number }
  }
}

/** Live trading terminal: real broker candlesticks with SMC overlays
 *  and entry/SL/TP levels. Renders nothing fabricated — empty until
 *  the backend delivers real broker candles over WebSocket. */
export function LiveTerminal() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const payload = useTerminalData()

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas || !payload || payload.candles.length === 0) return
    draw(canvas, payload)
  }, [payload])

  return (
    <section className="card wide">
      <h2>Live Trading Terminal</h2>
      {!payload || payload.candles.length === 0 ? (
        <p className="muted">Waiting for live broker candle data over WebSocket… (no simulated prices are ever shown)</p>
      ) : (
        <>
          <canvas ref={canvasRef} width={900} height={360} />
          <div className="legend">
            <span className="sw sweep" /> liquidity sweep
            <span className="sw fvg" /> fair value gap
            <span className="sw ob" /> order block
            <span className="sw entry" /> entry / SL / TP
          </div>
        </>
      )}
    </section>
  )
}

// simple bridge so the component can live alone in its file
import { useWebSocket } from '../useWebSocket'
function useTerminalData(): TerminalPayload | null {
  return useWebSocket<TerminalPayload>('/ws/terminal')
}

function draw(canvas: HTMLCanvasElement, payload: TerminalPayload) {
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const candles = payload.candles
  const W = canvas.width, H = canvas.height
  const pad = 40
  const hi = Math.max(...candles.map(c => c.high))
  const lo = Math.min(...candles.map(c => c.low))
  const span = hi - lo || 1
  const y = (p: number) => pad + (hi - p) / span * (H - 2 * pad)
  const cw = (W - 2 * pad) / candles.length

  ctx.clearRect(0, 0, W, H)
  // candles
  candles.forEach((c, i) => {
    const x = pad + i * cw + cw / 2
    ctx.strokeStyle = c.close >= c.open ? '#26a69a' : '#ef5350'
    ctx.fillStyle = ctx.strokeStyle
    ctx.beginPath()
    ctx.moveTo(x, y(c.high)); ctx.lineTo(x, y(c.low)); ctx.stroke()
    const bw = Math.max(cw * 0.6, 1)
    const top = y(Math.max(c.open, c.close))
    const bot = y(Math.min(c.open, c.close))
    ctx.fillRect(x - bw / 2, top, bw, Math.max(bot - top, 1))
  })
  // overlays
  const o = payload.overlays
  const xOf = (idx: number) => pad + idx * cw + cw / 2
  o?.sweeps?.forEach(s => {
    ctx.strokeStyle = '#ffca28'
    ctx.beginPath(); ctx.moveTo(pad, y(s.level)); ctx.lineTo(W - pad, y(s.level)); ctx.stroke()
  })
  o?.fvgs?.forEach(g => {
    ctx.fillStyle = g.direction === 'bullish' ? 'rgba(38,166,154,0.15)' : 'rgba(239,83,80,0.15)'
    ctx.fillRect(pad, y(g.top), W - 2 * pad, y(g.bottom) - y(g.top))
  })
  o?.order_blocks?.forEach(b => {
    ctx.fillStyle = 'rgba(126,87,194,0.18)'
    ctx.fillRect(xOf(b.index) - cw / 2, y(b.top), W - pad - (xOf(b.index) - cw / 2), y(b.bottom) - y(b.top))
  })
  const lv = o?.levels
  if (lv) {
    const line = (price: number, color: string) => {
      ctx.strokeStyle = color
      ctx.setLineDash([6, 4])
      ctx.beginPath(); ctx.moveTo(pad, y(price)); ctx.lineTo(W - pad, y(price)); ctx.stroke()
      ctx.setLineDash([])
    }
    line(lv.entry, '#42a5f5'); line(lv.sl, '#ef5350'); line(lv.tp, '#66bb6a')
  }
}
