import { useEffect, useState } from 'react'
import { api, type Basket, type Health, type Signal } from './api'
import { useWebSocket } from './useWebSocket'
import { MarketAnalyst } from './components/MarketAnalyst'
import { SignalEngine } from './components/SignalEngine'
import { LiveTerminal } from './components/LiveTerminal'
import { BasketManager } from './components/BasketManager'
import { RiskMonitor } from './components/RiskMonitor'
import { TradeJournal } from './components/TradeJournal'
import { SystemHealth } from './components/SystemHealth'

export default function App() {
  const [health, setHealth] = useState<Health | null>(null)
  const [signals, setSignals] = useState<Signal[]>([])
  const [basket, setBasket] = useState<Basket | null>(null)
  const ws = useWebSocket<{ type: string; payload: unknown }>('/ws')

  useEffect(() => {
    const load = () => {
      api.health().then(setHealth).catch(() => setHealth(null))
      api.signals().then(setSignals).catch(() => setSignals([]))
      api.basket().then(setBasket).catch(() => setBasket(null))
    }
    load()
    const id = setInterval(load, 10_000)
    return () => clearInterval(id)
  }, [])

  const wsData = ws?.type === 'basket' ? (ws.payload as Basket) : null
  const wsSignal =
    ws?.type === 'signal' ? ([ws.payload] as Signal[]) : null

  return (
    <div className="app">
      <header className="topbar">
        <h1>Trading Alchemy Engine</h1>
        <span className={`badge mode-${health?.mode ?? 'unknown'}`}>
          {health ? `${health.mode.toUpperCase()}${health.live_trading ? ' · LIVE TRADING' : ''}` : '…'}
        </span>
      </header>
      <main className="grid">
        <MarketAnalyst signal={wsSignal?.[0] ?? signals[0] ?? null} />
        <SignalEngine signals={wsSignal ?? signals} />
        <LiveTerminal />
        <BasketManager basket={wsData ?? basket} />
        <RiskMonitor health={health} basket={wsData ?? basket} />
        <TradeJournal />
        <SystemHealth health={health} />
      </main>
      <footer className="disclaimer">
        AI confidence scores are evidence scores, not guaranteed probabilities of
        profit. The -$500 basket threshold is a loss trigger, not a guaranteed
        maximum loss — slippage, gaps and execution delays can cause the realized
        loss to exceed it. All balances, prices and P/L come from live broker data.
      </footer>
    </div>
  )
}
