import { useEffect, useRef, useState } from 'react'

/** Real-time WebSocket updates with automatic reconnection. */
export function useWebSocket<T>(path: string): T | null {
  const [data, setData] = useState<T | null>(null)
  const retry = useRef(0)

  useEffect(() => {
    let ws: WebSocket | null = null
    let closed = false

    const connect = () => {
      const proto = location.protocol === 'https:' ? 'wss' : 'ws'
      ws = new WebSocket(`${proto}://${location.host}${path}`)
      ws.onmessage = (e) => {
        retry.current = 0
        try {
          setData(JSON.parse(e.data))
        } catch {
          /* ignore malformed frames */
        }
      }
      ws.onclose = () => {
        if (closed) return
        const delay = Math.min(1000 * 2 ** retry.current++, 30_000)
        setTimeout(connect, delay)
      }
      ws.onerror = () => ws?.close()
    }
    connect()
    return () => {
      closed = true
      ws?.close()
    }
  }, [path])

  return data
}
