import { format, parseISO, differenceInDays } from 'date-fns'
import { Calendar, Landmark } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import type { EventsData } from '../types'

interface Props {
  events: EventsData
}

const RELEASE_LABELS: Record<string, string> = {
  BMO: 'Pre-market',
  AMC: 'After-hours',
  TNS: '',
  '':  '',
}

export default function EventCalendar({ events }: Props) {
  const today = new Date()
  const navigate = useNavigate()

  return (
    <div className="space-y-4">
      {/* Fed / FOMC meetings */}
      {events.fomc.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 flex items-center gap-1.5">
            <Landmark size={12} />
            Fed Rate Decisions
          </h4>
          <ul className="space-y-1.5">
            {events.fomc.map((e) => {
              const dt = parseISO(e.meeting_date)
              const daysUntil = differenceInDays(dt, today)
              if (daysUntil < -1) return null  // skip past events
              return (
                <li key={e.meeting_date} className="flex items-center justify-between rounded-lg bg-slate-800/50 px-3 py-2">
                  <span className="text-sm text-slate-300">{e.description}</span>
                  <span className={`text-xs font-medium flex-shrink-0 ml-2 ${daysUntil <= 7 ? 'text-amber-400' : 'text-slate-400'}`}>
                    {daysUntil === 0 ? 'TODAY' : daysUntil === 1 ? 'Tomorrow' : `${format(dt, 'MMM d')}`}
                  </span>
                </li>
              )
            })}
          </ul>
        </div>
      )}

      {/* Earnings */}
      {events.earnings.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 flex items-center gap-1.5">
            <Calendar size={12} />
            Upcoming Earnings
          </h4>
          <ul className="space-y-1.5">
            {events.earnings.slice(0, 20).map((e) => {
              const dt = parseISO(e.report_date)
              const daysUntil = differenceInDays(dt, today)
              const isUrgent = daysUntil <= 3
              const timeLabel = RELEASE_LABELS[e.release_time] ?? e.release_time
              return (
                <li key={`${e.ticker}-${e.report_date}`} className="flex items-center justify-between rounded-lg bg-slate-800/50 px-3 py-2">
                  <div className="min-w-0">
                    <button
                      onClick={() => navigate(`/stock/${e.ticker}`)}
                      className="text-sm font-semibold text-indigo-300 hover:text-white transition-colors"
                    >
                      {e.ticker}
                    </button>
                    {timeLabel && (
                      <span className="ml-1.5 text-xs text-slate-500">{timeLabel}</span>
                    )}
                    {e.estimate_eps !== 0 && (
                      <span className="ml-1.5 text-xs text-slate-600">EPS est: {e.estimate_eps.toFixed(2)}</span>
                    )}
                  </div>
                  <span className={`text-xs font-medium flex-shrink-0 ml-2 ${isUrgent ? 'text-orange-400' : 'text-slate-400'}`}>
                    {daysUntil === 0 ? 'TODAY' : daysUntil === 1 ? 'Tomorrow' : format(dt, 'MMM d')}
                  </span>
                </li>
              )
            })}
          </ul>
        </div>
      )}

      {events.fomc.length === 0 && events.earnings.length === 0 && (
        <p className="text-sm text-slate-500 text-center py-4">No upcoming events.</p>
      )}
    </div>
  )
}
