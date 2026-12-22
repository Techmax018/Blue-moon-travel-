import type { Signal } from '../api'

const fmt = (n: number) => n.toFixed(2)

export function MarketAnalyst({ signal }: { signal: Signal | null }) {
  if (!signal) {
    return (
      <section className="card">
        <h2>AI Market Analyst</h2>
        <p className="muted">STANDBY — no complete SMC setup on live data yet.</p>
      </section>
    )
  }
  const regime = signal.rationale.match(/Regime: ([a-z]+)/)?.[1] ?? '—'
  return (
    <section className="card">
      <h2>AI Market Analyst</h2>
      <div className="kv">
        <div>Current bias</div>
        <div className={`dir-${signal.direction}`}>{signal.direction.toUpperCase()}</div>
        <div>Market regime</div>
        <div className="capitalize">{regime}</div>
      </div>
      <p className="rationale">{signal.rationale}</p>
    </section>
  )
}

export function SignalEngine({ signals }: { signals: Signal[] }) {
  return (
    <section className="card">
      <h2>AI Signal Engine</h2>
      {signals.length === 0 ? (
        <p className="muted">STANDBY — no setups detected. Rejected/incomplete conditions are listed here when present.</p>
      ) : (
        <ul className="signals">
          {signals.map((s, i) => (
            <li key={i} className={`state-${s.engine_state.toLowerCase()}`}>
              <div className="row">
                <strong>{s.symbol}</strong>
                <span className={`dir-${s.direction}`}>{s.direction}</span>
                <span className="badge">{s.engine_state}</span>
                <span className="muted">confidence {fmt(s.confidence * 100)}% (evidence score, not profit probability)</span>
              </div>
              <div className="row levels">
                <span>entry {fmt(s.entry)}</span>
                <span>SL {fmt(s.stop_loss)}</span>
                <span>TP {fmt(s.take_profit)}</span>
                <span>R:R {fmt(s.risk_reward)}</span>
              </div>
              {s.rejected_for.length > 0 && (
                <div className="rejected">rejected: {s.rejected_for.join(', ')}</div>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
