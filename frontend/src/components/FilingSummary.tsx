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

  // Prefer the most recent filing that has a summary; fall back to latest
  const withSummary = filings.find(f => f.summary)
  const latest = filings[0]
  const displayed = withSummary ?? latest

  return (
    <div className="space-y-4">
      {/* Show the most recent filing as header, note if summary is from an older one */}
      <div className="flex items-center gap-2 text-sm text-slate-400">
        <FileText size={14} />
        <span className="font-semibold text-white">{latest.form_type}</span>
        <span>· Filed {format(parseISO(latest.filed_date), 'MMM d, yyyy')}</span>
        {displayed.revenue_trend && (
          <span className={`ml-auto font-semibold ${TREND_COLORS[displayed.revenue_trend] ?? 'text-slate-400'}`}>
            Revenue: {displayed.revenue_trend}
          </span>
        )}
      </div>
      {withSummary && withSummary !== latest && (
        <p className="text-xs text-slate-500 italic">
          Summary from {withSummary.form_type} filed {format(parseISO(withSummary.filed_date), 'MMM d, yyyy')}
          {' '}· newer filing summary pending
        </p>
      )}

      {displayed.summary ? (
        <div className="space-y-3">
          <div className="rounded-lg bg-slate-800/50 p-3">
            <p className="text-sm text-slate-300 leading-relaxed">{displayed.summary}</p>
          </div>

          {displayed.investment_relevance && (
            <div className="rounded-lg bg-sky-900/20 border border-sky-800/30 p-3">
              <p className="text-xs font-semibold text-sky-400 mb-1">Investment Relevance</p>
              <p className="text-sm text-slate-300">{displayed.investment_relevance}</p>
            </div>
          )}

          {displayed.guidance && displayed.guidance !== 'not provided' && (
            <div className="rounded-lg bg-violet-900/20 border border-violet-800/30 p-3">
              <p className="text-xs font-semibold text-violet-400 mb-1">Management Guidance</p>
              <p className="text-sm text-slate-300">{displayed.guidance}</p>
            </div>
          )}

          {displayed.key_risks && (
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <AlertTriangle size={11} />
                Key Risks
              </p>
              <ul className="space-y-1">
                {parseRisks(displayed.key_risks!).map((risk, i) => (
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
  if (!raw) return []
  // Try standard JSON first
  try {
    const parsed = JSON.parse(raw)
    if (Array.isArray(parsed)) return parsed.map(String).filter(Boolean)
  } catch {}
  // Handle Python str(list) format: ['item1', 'item2'] — single quotes, not valid JSON
  try {
    const json = raw
      .replace(/^\[/, '[')
      .replace(/'/g, '"')        // single → double quotes
      .replace(/,\s*]/, ']')     // trailing comma
    const parsed = JSON.parse(json)
    if (Array.isArray(parsed)) return parsed.map(String).filter(Boolean)
  } catch {}
  // Last resort: split by comma if it looks like a flat list string
  if (raw.startsWith('[') && raw.endsWith(']')) {
    return raw
      .slice(1, -1)
      .split(/,\s*(?=['"])/)
      .map(s => s.replace(/^['"]|['"]$/g, '').trim())
      .filter(Boolean)
  }
  return raw.split('\n').filter(Boolean)
}
