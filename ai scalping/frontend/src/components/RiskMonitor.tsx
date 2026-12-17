import type { Basket, Health, Signal } from '../api'

export function RiskMonitor({ health, basket, signals }:
  { health: Health | null; basket: Basket | null; signals?: Signal[] }) {
  const warnings: string[] = []
  if (health && !health.live_trading)
    warnings.push(`Live trading is DISABLED — running in ${health.mode} mode.`)
  if (health && health.data_freshness_seconds !== null && health.data_freshness_seconds > 120)
    warnings.push('Market data is stale — new entries blocked.')
  if (basket?.liquidating)
    warnings.push('Basket liquidation in progress — new entries blocked.')
  if (signals?.some(s => s.engine_state === 'BLOCKED'))
    warnings.push('One or more setups were blocked by the risk engine.')

  return (
    <section className="card">
      <h2>AI Risk Monitor</h2>
      <div className="kv">
        <div>Exposure</div>
        <div>{basket ? `${(basket.open_profit + basket.realized_pnl).toFixed(2)} USD net` : '—'}</div>
        <div>Daily loss limit</div><div>5% of day-start balance</div>
        <div>Risk per trade</div><div>1% of balance</div>
        <div>Min R:R</div><div>3.0</div>
        <div>Max positions</div><div>5</div>
      </div>
      {warnings.length === 0 ? (
        <p className="muted">No risk warnings.</p>
      ) : (
        <ul className="warnings">
          {warnings.map((w, i) => <li key={i}>{w}</li>)}
        </ul>
      )}
    </section>
  )
}
