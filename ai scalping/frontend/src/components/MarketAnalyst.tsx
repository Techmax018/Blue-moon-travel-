import type { Signal } from '../api'
import { SignalEngine } from './SignalEngine'
export { MarketAnalyst } from './SignalEngine'

// MarketAnalyst re-uses Signal's shape; keep the file self-contained
export function MarketAnalystCard({ signal }: { signal: Signal | null }) {
  return <SignalEngine signals={signal ? [signal] : []} />
}
