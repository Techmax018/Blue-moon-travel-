import type { Basket } from '../api'

const fmt = (n: number) => n.toFixed(2)

export function BasketManager({ basket }: { basket: Basket | null }) {
  if (!basket) {
    return (
      <section className="card">
        <h2>Basket Manager</h2>
        <p className="muted">Waiting for live broker basket data…</p>
      </section>
    )
  }
  const pct = Math.min(100, Math.max(0,
    ((basket.net_pnl - basket.stop_loss_threshold) /
     (basket.take_profit_threshold - basket.stop_loss_threshold)) * 100))
  return (
    <section className="card">
      <h2>Basket Manager</h2>
      <div className={`net-pnl ${basket.net_pnl >= 0 ? 'pos' : 'neg'}`}>
        ${fmt(basket.net_pnl)}{' '}
        <span className="muted small">net basket P/L</span>
      </div>
      <div className="thresholds">
        <div className="meter">
          <div className="meter-fill" style={{ width: `${pct}%` }} />
          <div className="meter-sl" title="global stop" />
        </div>
        <div className="row spread">
          <span className="neg">SL −${fmt(Math.abs(basket.stop_loss_threshold))}</span>
          <span className="pos">TP ${fmt(basket.take_profit_threshold)}</span>
        </div>
      </div>
      <div className="kv">
        <div>Realized P/L</div><div>${fmt(basket.realized_pnl)}</div>
        <div>Open profit</div><div>${fmt(basket.open_profit)}</div>
        <div>Swaps</div><div>${fmt(basket.open_swap)}</div>
        <div>Commissions</div><div>${fmt(basket.open_commission)}</div>
        <div>Fees</div><div>${fmt(basket.open_fees)}</div>
        <div>Liquidating</div>
        <div>{basket.liquidating ? 'YES — new entries blocked' : 'no'}</div>
      </div>
      <p className="warning small">{basket.note}</p>
    </section>
  )
}
