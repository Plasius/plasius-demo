import { useEffect } from 'react'
import { X, AlertTriangle, Zap, TrendingUp } from 'lucide-react'
import { useAlertStore } from '../store/alertStore'
import { dismissAlert } from '../api/alerts'

const TYPE_STYLES: Record<string, string> = {
  earnings: 'bg-red-600',
  fomc: 'bg-red-800',
  news: 'bg-orange-600',
}

const TYPE_ICONS: Record<string, React.ElementType> = {
  earnings: TrendingUp,
  fomc: Zap,
  news: AlertTriangle,
}

export default function AlertBanner() {
  const { alerts, pruneExpired, dismissAlert: localDismiss } = useAlertStore()

  useEffect(() => {
    const interval = setInterval(pruneExpired, 30000)
    return () => clearInterval(interval)
  }, [pruneExpired])

  if (alerts.length === 0) return null

  const handleDismiss = async (id: number) => {
    localDismiss(id)
    try { await dismissAlert(id) } catch { /* best-effort */ }
  }

  return (
    <div className="fixed top-0 left-0 right-0 z-50 flex flex-col gap-px">
      {alerts.slice(0, 3).map((alert) => {
        const bg = TYPE_STYLES[alert.alert_type] ?? 'bg-red-600'
        const Icon = TYPE_ICONS[alert.alert_type] ?? AlertTriangle
        return (
          <div
            key={alert.id}
            className={`${bg} alert-pulse flex items-center gap-3 px-4 py-2.5 text-white shadow-lg`}
          >
            <Icon size={16} className="flex-shrink-0" />
            <span className="flex-1 text-sm font-medium">{alert.message}</span>
            {alert.ticker && (
              <span className="rounded bg-white/20 px-2 py-0.5 text-xs font-bold">
                {alert.ticker}
              </span>
            )}
            <button
              onClick={() => handleDismiss(alert.id)}
              className="ml-2 rounded p-0.5 hover:bg-white/20 transition-colors"
              aria-label="Dismiss"
            >
              <X size={14} />
            </button>
          </div>
        )
      })}
    </div>
  )
}
