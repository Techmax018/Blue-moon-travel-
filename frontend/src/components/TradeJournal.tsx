interface JournalEntry {
  ts: string
  symbol: string
  direction: string
  decision: string          // eligible | rejected | standby
  rationale: string
  execution: {
    client_order_id: string
    broker_ticket: number | null
    volume: number
    ack: string
  } | null
  snapshot_url: string | null   // chart snapshot stored by the backend
  post_trade: string | null
}

/** AI Trade Journal — chart snapshots, decisions, execution details and
 *  post-trade analysis. Rendered only from backend-provided records. */
export function TradeJournal({ entries }: { entries?: JournalEntry[] }) {
  const list = entries ?? []
  return (
    <section className="card wide">
      <h2>AI Trade Journal</h2>
      {list.length === 0 ? (
        <p className="muted">No journal entries yet. Every setup decision and execution is recorded here with its chart snapshot.</p>
      ) : (
        <ul className="journal">
          {list.map((e, i) => (
            <li key={i} className={`state-${e.decision}`}>
              <div className="row">
                <strong>{e.ts}</strong>
                <span>{e.symbol}</span>
                <span className={`dir-${e.direction}`}>{e.direction}</span>
                <span className="badge">{e.decision}</span>
              </div>
              {e.snapshot_url && (
                <a href={e.snapshot_url} target="_blank" rel="noreferrer">
                  <img src={e.snapshot_url} alt="setup snapshot" className="snapshot" />
                </a>
              )}
              <p className="small">{e.rationale}</p>
              {e.execution && (
                <p className="small muted">
                  order {e.execution.client_order_id} · ticket {e.execution.broker_ticket ?? '—'} ·
                  vol {e.execution.volume} · {e.execution.ack}
                </p>
              )}
              {e.post_trade && <p className="small post">{e.post_trade}</p>}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
