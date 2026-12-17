import type { Health } from '../api'

const dot = (ok: boolean | null | undefined) =>
  ok === null || ok === undefined ? 'dot unknown' : ok ? 'dot ok' : 'dot down'

export function SystemHealth({ health }: { health: Health | null }) {
  const mt5 = health?.mt5_connection ?? null
  const dataAge = health?.data_freshness_seconds ?? null
  const dataFresh = dataAge !== null && dataAge <= 120
  const hb = health?.ea_heartbeat_age_seconds ?? null
  const hbFresh = hb !== null && hb <= 60
  return (
    <section className="card">
      <h2>System Health</h2>
      <div className="kv">
        <div><span className={dot(mt5)} /> MT5 connection</div>
        <div>{mt5 === null ? 'unknown' : mt5 ? 'connected' : 'DISCONNECTED'}</div>
        <div><span className={dot(dataAge === null ? null : dataFresh)} /> Data freshness</div>
        <div>{dataAge === null ? 'no ticks' : `${dataAge.toFixed(0)}s old`}</div>
        <div><span className="dot ok" /> AI service</div>
        <div>{health?.ai_service ?? 'unknown'}</div>
        <div><span className={dot(hb === null ? null : hbFresh)} /> EA heartbeat</div>
        <div>{hb === null ? 'no heartbeat' : `${hb.toFixed(0)}s ago`}</div>
        <div>Mode</div>
        <div className="capitalize">{health?.mode ?? '—'}</div>
      </div>
    </section>
  )
}
