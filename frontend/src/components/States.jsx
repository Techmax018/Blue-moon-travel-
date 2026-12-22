import { AlertCircle, LoaderCircle, RefreshCw } from 'lucide-react'

export function LoadingState({ label = 'Preparing your journey' }) {
  return (
    <div className="loading-state" role="status" aria-live="polite">
      <span className="loader-mark"><img src="/android-chrome-192x192.png" alt="" /><LoaderCircle size={17} /></span>
      <span>{label}</span>
    </div>
  )
}

export function Notice({ children, tone = 'info', onRetry }) {
  return (
    <div className={`notice notice-${tone}`} role={tone === 'error' ? 'alert' : 'status'}>
      <AlertCircle size={18} />
      <span>{children}</span>
      {onRetry && (
        <button className="notice-retry" type="button" onClick={onRetry}>
          <RefreshCw size={14} /> Retry
        </button>
      )}
    </div>
  )
}

export function PageIntro({ eyebrow, title, children }) {
  return (
    <div className="page-intro">
      <span className="eyebrow">{eyebrow}</span>
      <h1>{title}</h1>
      {children && <p>{children}</p>}
    </div>
  )
}
