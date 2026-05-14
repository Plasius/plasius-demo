import { format, parseISO, differenceInDays } from 'date-fns'
import type { EventsData } from '../types'

interface Props {
  events: EventsData
}

// Visual config per event type
const EVENT_CONFIG: Record<string, {
  label: string
  color: string        // text color
  bg: string           // background
  border: string       // border
  dot: string          // bullet dot
}> = {
  fomc: {
    label: 'Fed Decision',
    color: 'text-violet-300',
    bg: 'bg-violet-950/40',
    border: 'border-violet-800/40',
    dot: 'bg-violet-400',
  },
  fomc_minutes: {
    label: 'Fed Minutes',
    color: 'text-violet-400',
    bg: 'bg-violet-950/20',
    border: 'border-violet-800/20',
    dot: 'bg-violet-600',
  },
  cpi: {
    label: 'CPI',
    color: 'text-sky-300',
    bg: 'bg-sky-950/30',
    border: 'border-sky-800/30',
    dot: 'bg-sky-400',
  },
  ppi: {
    label: 'PPI',
    color: 'text-sky-400',
    bg: 'bg-sky-950/20',
    border: 'border-sky-800/20',
    dot: 'bg-sky-600',
  },
  nfp: {
    label: 'Jobs',
    color: 'text-emerald-300',
    bg: 'bg-emerald-950/30',
    border: 'border-emerald-800/30',
    dot: 'bg-emerald-400',
  },
  pce: {
    label: 'PCE',
    color: 'text-amber-300',
    bg: 'bg-amber-950/30',
    border: 'border-amber-800/30',
    dot: 'bg-amber-400',
  },
  gdp: {
    label: 'GDP',
    color: 'text-rose-300',
    bg: 'bg-rose-950/30',
    border: 'border-rose-800/30',
    dot: 'bg-rose-400',
  },
  retail_sales: {
    label: 'Retail Sales',
    color: 'text-orange-300',
    bg: 'bg-orange-950/20',
    border: 'border-orange-800/20',
    dot: 'bg-orange-500',
  },
}

const DEFAULT_CONFIG = {
  label: 'Event',
  color: 'text-slate-300',
  bg: 'bg-slate-800/40',
  border: 'border-slate-700/30',
  dot: 'bg-slate-500',
}

function daysLabel(daysUntil: number): string {
  if (daysUntil === 0) return 'TODAY'
  if (daysUntil === 1) return 'Tomorrow'
  if (daysUntil <= 7) return `${daysUntil}d`
  return ''
}

export default function EventCalendar({ events }: Props) {
  const today = new Date()
  const sorted = [...events.events].sort(
    (a, b) => a.event_date.localeCompare(b.event_date)
  )

  if (sorted.length === 0) {
    return (
      <p className="text-sm text-slate-500 text-center py-4">No upcoming macro events.</p>
    )
  }

  return (
    <div className="space-y-1.5">
      {sorted.map((e) => {
        const dt = parseISO(e.event_date)
        const daysUntil = differenceInDays(dt, today)
        const cfg = EVENT_CONFIG[e.event_type] ?? DEFAULT_CONFIG
        const isUrgent = daysUntil <= 5
        const dayStr = daysLabel(daysUntil)

        return (
          <div
            key={e.id}
            className={`flex items-start gap-2.5 rounded-lg border px-3 py-2 ${cfg.bg} ${cfg.border}`}
          >
            {/* colored dot */}
            <span className={`mt-1.5 flex-shrink-0 h-1.5 w-1.5 rounded-full ${cfg.dot}`} />

            <div className="flex-1 min-w-0">
              {/* type badge + title */}
              <div className="flex items-center gap-1.5 flex-wrap">
                <span className={`text-[10px] font-bold uppercase tracking-wider ${cfg.color}`}>
                  {cfg.label}
                </span>
                <span className="text-xs text-slate-300 leading-snug">{e.title.replace(/^[A-Z]+ — /, '')}</span>
              </div>
              {/* description — only if not too long */}
              {e.description && (
                <p className="text-[11px] text-slate-500 mt-0.5 leading-snug line-clamp-1">{e.description}</p>
              )}
            </div>

            {/* date */}
            <div className="flex-shrink-0 text-right">
              {dayStr ? (
                <span className={`text-xs font-bold ${isUrgent ? 'text-orange-400' : 'text-amber-500'}`}>
                  {dayStr}
                </span>
              ) : (
                <span className="text-xs text-slate-500">{format(dt, 'MMM d')}</span>
              )}
              {e.impact === 'high' && (
                <span className="block text-[9px] text-slate-600 uppercase tracking-wide">high impact</span>
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}
