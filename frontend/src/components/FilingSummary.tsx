import { FileText, AlertTriangle } from 'lucide-react'
import type { Filing } from '../types'
import { format, parseISO } from 'date-fns'

interface Props {
  filings: Filing[]
}

const TREND_COLORS: Record<string, string> = {
  accelerating: 'text-emerald-400',
  stable: 'text-sky-400',
  decelerating: 'text-amber-400',
  declining: 'text-red-400',
}

export default function FilingSummary({ filings }: Props) {
  if (filings.length === 0) {
    return <p className="text-sm text-slate-500 text-center py-4">No filings indexed yet.</p>
  }

  const latest = filings[0]

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 text-sm text-slate-400">
        <FileText size={14} />
        <span className="font-semibold text-white">{latest.form_type}</span>
        <span>· Filed {format(parseISO(latest.filed_date), 'MMM d, yyyy')}</span>
        {latest.revenue_trend && (
          <span className={`ml-auto font-semibold ${TREND_COLORS[latest.revenue_trend] ?? 'text-slate-400'}`}>
            Revenue: {latest.revenue_trend}
          </span>
        )}
      </div>

      {latest.summary ? (
        <div className="space-y-3">
          <div className="rounded-lg bg-slate-800/50 p-3">
            <p className="text-sm text-slate-300 leading-relaxed">{latest.summary}</p>
          </div>

          {latest.investment_relevance && (
            <div className="rounded-lg bg-sky-900/20 border border-sky-800/30 p-3">
              <p className="text-xs font-semibold text-sky-400 mb-1">Investment Relevance</p>
              <p className="text-sm text-slate-300">{latest.investment_relevance}</p>
            </div>
          )}

          {latest.guidance && latest.guidance !== 'not provided' && (
            <div className="rounded-lg bg-violet-900/20 border border-violet-800/30 p-3">
              <p className="text-xs font-semibold text-violet-400 mb-1">Management Guidance</p>
              <p className="text-sm text-slate-300">{latest.guidance}</p>
            </div>
          )}

          {latest.key_risks && (
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <AlertTriangle size={11} />
                Key Risks
              </p>
              <ul className="space-y-1">
                {parseRisks(latest.key_risks).map((risk, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-slate-400">
                    <span className="mt-1.5 flex-shrink-0 h-1.5 w-1.5 rounded-full bg-red-500" />
                    {risk}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      ) : (
        <p className="text-sm text-slate-500 italic">
          AI summary pending — will be generated during weekly analysis run.
        </p>
      )}

      {filings.length > 1 && (
        <p className="text-xs text-slate-600">+{filings.length - 1} older filing(s) indexed</p>
      )}
    </div>
  )
}

function parseRisks(raw: string): string[] {
  try {
    const parsed = JSON.parse(raw)
    if (Array.isArray(parsed)) return parsed.map(String)
  } catch {}
  return raw.split('\n').filter(Boolean)
}
