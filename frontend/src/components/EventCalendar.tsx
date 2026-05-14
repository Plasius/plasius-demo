import { format, parseISO, differenceInDays } from 'date-fns'
import { Calendar, Zap } from 'lucide-react'
import type { EventsData } from '../types'

interface Props {
  events: EventsData
}

export default function EventCalendar({ events }: Props) {
  const today = new Date()

  return (
    <div className="space-y-4">
      {events.fomc.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 flex items-center gap-1.5">
            <Zap size={12} />
            FOMC Meetings
          </h4>
          <ul className="space-y-1.5">
            {events.fomc.map((e) => {
              const dt = parseISO(e.meeting_date)
              const daysUntil = differenceInDays(dt, today)
              return (
                <li key={e.meeting_date} className="flex items-center justify-between rounded-lg bg-slate-800/50 px-3 py-2">
                  <span className="text-sm text-slate-300">{e.description}</span>
                  <span className="text-xs text-amber-400 font-medium">
                    {format(dt, 'MMM d')} {daysUntil === 0 ? '— TODAY' : `(in ${daysUntil}d)`}
                  </span>
                </li>
              )
            })}
          </ul>
        </div>
      )}

      {events.earnings.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 flex items-center gap-1.5">
            <Calendar size={12} />
            Upcoming Earnings
          </h4>
          <ul className="space-y-1.5">
            {events.earnings.slice(0, 15).map((e) => {
              const dt = parseISO(e.report_date)
              const daysUntil = differenceInDays(dt, today)
              const isUrgent = daysUntil <= 7
              return (
                <li key={`${e.ticker}-${e.report_date}`} className="flex items-center justify-between rounded-lg bg-slate-800/50 px-3 py-2">
                  <div>
                    <span className="text-sm font-semibold text-white">{e.ticker}</span>
                    <span className="ml-2 text-xs text-slate-400">{e.release_time}</span>
                    {e.estimate_eps !== 0 && (
                      <span className="ml-2 text-xs text-slate-500">EPS est: {e.estimate_eps.toFixed(2)}</span>
                    )}
                  </div>
                  <span className={`text-xs font-medium ${isUrgent ? 'text-orange-400' : 'text-slate-400'}`}>
                    {format(dt, 'MMM d')} {daysUntil === 0 ? '— TODAY' : `(${daysUntil}d)`}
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
