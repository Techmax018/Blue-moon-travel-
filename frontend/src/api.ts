/** API client — no API keys or broker credentials live in the frontend.
 *  Auth is via a short-lived session token issued by the backend. */

const BASE = import.meta.env.VITE_API_BASE ?? ''

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      'X-Session-Token': sessionStorage.getItem('tae_session') ?? '',
      ...(init?.headers ?? {}),
    },
  })
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`)
  return res.json()
}

export interface Signal {
  symbol: string
  direction: 'bullish' | 'bearish'
  engine_state: 'STANDBY' | 'ELIGIBLE' | 'BLOCKED'
  confidence: number // evidence score 0..1, NOT a profit probability
  entry: number
  stop_loss: number
  take_profit: number
  risk_reward: number
  rationale: string
  rejected_for: string[]
}

export interface Basket {
  net_pnl: number
  realized_pnl: number
  open_profit: number
  open_swap: number
  open_commission: number
  open_fees: number
  stop_loss_threshold: number
  take_profit_threshold: number
  liquidating: boolean
  note: string
}

export interface Health {
  mt5_connection: boolean
  data_freshness_seconds: number | null
  ai_service: string
  ea_heartbeat_age_seconds: number | null
  mode: string
  live_trading: boolean
}

export const api = {
  health: () => request<Health>('/api/health'),
  signals: () => request<Signal[]>('/api/signals/latest'),
  basket: () => request<Basket>('/api/basket'),
}
