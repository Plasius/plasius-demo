import { TrendingUp, TrendingDown, Calendar, Star } from 'lucide-react'
import { format, parseISO } from 'date-fns'
import ScoreBadge from './ScoreBadge'
import type { Recommendation } from '../types'

interface Props {
  rec: Recommendation
  onClick: () => void
  watchlisted?: boolean
}

export default function StockCard({ rec, onClick, watchlisted }: Props) {
  return (
    <button
      onClick={onClick}
      className={`w-full rounded-xl border p-4 text-left transition-all hover:bg-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500/50 ${
        watchlisted
          ? 'border-indigo-800/60 bg-indigo-950/20 hover:border-indigo-700/60'
          : 'border-slate-800 bg-slate-900/60 hover:border-slate-600'
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-base font-bold text-white">{rec.ticker}</span>
            {rec.current_price > 0 && (
              <span className="text-sm font-semibold text-slate-200">${rec.current_price.toFixed(2)}</span>
            )}
            {watchlisted && (
              <span className="flex items-center gap-1 rounded bg-indigo-500/15 px-1.5 py-0.5 text-xs font-semibold text-indigo-400 border border-indigo-500/25">
                <Star size={9} />
                Watching
              </span>
            )}
            {rec.is_overvalued && (
              <span className="rounded bg-orange-500/20 px-1.5 py-0.5 text-xs font-semibold text-orange-400 border border-orange-500/30">
                Overvalued
              </span>
            )}
            {rec.has_upcoming_earnings && (
              <span className="flex items-center gap-1 rounded bg-violet-500/20 px-1.5 py-0.5 text-xs font-semibold text-violet-400 border border-violet-500/30">
                <Calendar size={10} />
                {rec.earnings_date
                  ? `Earnings ${format(parseISO(rec.earnings_date), 'MMM d')}`
                  : 'Earnings soon'}
              </span>
            )}
          </div>
          <p className="mt-0.5 truncate text-sm text-slate-400">{rec.name}</p>
          <p className="truncate text-xs text-slate-500">{rec.industry || rec.sector}</p>
          <div className="flex items-center gap-1.5 flex-wrap mt-0.5">
            {rec.market_cap > 0 && (
              <span className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-800/60 px-1.5 py-0.5 text-[10px] font-semibold text-slate-300">
                Cap <span className="text-white">{fmtCap(rec.market_cap)}</span>
              </span>
            )}
            <span className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[10px] font-semibold ${
              rec.eps_ttm > 0 ? 'border-emerald-800/40 bg-emerald-950/20 text-slate-300' :
              rec.eps_ttm < 0 ? 'border-red-800/40 bg-red-950/20 text-slate-300' :
              'border-slate-700 bg-slate-800/60 text-slate-500'
            }`}>
              EPS <span className={rec.eps_ttm > 0 ? 'text-emerald-400' : rec.eps_ttm < 0 ? 'text-red-400' : 'text-slate-500'}>
                {rec.eps_ttm !== 0 ? `${rec.eps_ttm >= 0 ? '$' : '-$'}${Math.abs(rec.eps_ttm).toFixed(2)}` : 'N/A'}
              </span>
            </span>
          </div>
        </div>
        <ScoreBadge score={rec.composite_score} recommendation={rec.recommendation} />
      </div>

      <div className="mt-3 grid grid-cols-4 gap-2 text-center">
        <Metric label="P/E" value={rec.pe_ttm > 0 ? rec.pe_ttm.toFixed(1) : 'N/A'} sub={peCategory(rec.pe_ttm)} />
        <Metric label="P/S" value={rec.ps_ttm > 0 ? rec.ps_ttm.toFixed(1) : 'N/A'} sub={psCategory(rec.ps_ttm)} />
        <Metric
          label="Trend"
          value={
            <span className={`flex items-center justify-center gap-0.5 ${rec.is_trending_up ? 'text-emerald-400' : 'text-slate-500'}`}>
              {rec.is_trending_up ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
              {rec.is_trending_up ? 'Up' : 'Flat'}
            </span>
          }
        />
        <Metric
          label="Cross"
          value={
            <span className={rec.golden_cross ? (rec.golden_cross_days <= 90 ? 'text-amber-300' : 'text-amber-500') : 'text-slate-500'}>
              {rec.golden_cross
                ? rec.golden_cross_days <= 90
                  ? `✓ ${rec.golden_cross_days}d`
                  : `✓ ${Math.round(rec.golden_cross_days / 21)}mo`
                : '—'}
            </span>
          }
        />
      </div>

      {/* Sentiment badges row */}
      <div className="mt-2.5 flex items-center gap-1.5 flex-wrap">
        <SentimentBadge label="Media" score={rec.news_score} icon="📰" />
        <SentimentBadge label="Filings" score={rec.filing_score} icon="📄" />
      </div>

      {/* Score bar */}
      <div className="mt-2 flex gap-1">
        <div
          className="h-1 rounded-full bg-sky-500 transition-all"
          style={{ width: `${Math.round(rec.trend_score * 100)}%`, maxWidth: '50%' }}
          title={`Trend score: ${Math.round(rec.trend_score * 100)}`}
        />
        <div
          className="h-1 rounded-full bg-violet-500 transition-all"
          style={{ width: `${Math.round(rec.valuation_score * 100)}%`, maxWidth: '50%' }}
          title={`Valuation score: ${Math.round(rec.valuation_score * 100)}`}
        />
      </div>
    </button>
  )
}

function fmtCap(cap: number): string {
  if (cap >= 1e12) return `$${(cap / 1e12).toFixed(1)}T`
  if (cap >= 1e9)  return `$${(cap / 1e9).toFixed(1)}B`
  if (cap >= 1e6)  return `$${(cap / 1e6).toFixed(0)}M`
  return `$${cap.toFixed(0)}`
}

function peCategory(pe: number): { text: string; color: string } | null {
  if (pe <= 0)  return null   // N/A — no label, value speaks for itself
  if (pe < 15)  return { text: 'value',     color: 'text-emerald-400' }
  if (pe < 25)  return { text: 'fair',      color: 'text-sky-400' }
  if (pe < 40)  return { text: 'growth',    color: 'text-amber-400' }
  if (pe < 80)  return { text: 'pricey',    color: 'text-orange-400' }
  return          { text: 'expensive', color: 'text-red-400' }
}

function psCategory(ps: number): { text: string; color: string } | null {
  if (ps <= 0)  return null   // N/A — no label
  if (ps < 1)   return { text: 'cheap',  color: 'text-emerald-400' }
  if (ps < 3)   return { text: 'fair',   color: 'text-sky-400' }
  if (ps < 8)   return { text: 'pricey', color: 'text-orange-400' }
  return          { text: 'rich',    color: 'text-red-400' }
}

function Metric({ label, value, sub }: {
  label: string
  value: React.ReactNode
  sub?: { text: string; color: string } | null
}) {
  return (
    <div>
      <p className="text-xs text-slate-500">{label}</p>
      <p className="text-xs font-semibold text-slate-300">{value}</p>
      {sub && <p className={`text-[10px] font-medium ${sub.color}`}>{sub.text}</p>}
    </div>
  )
}

/** Maps a 0-1 score to one of 5 sentiment categories */
function sentimentCategory(score: number): { text: string; color: string; bg: string } {
  if (score >= 0.75) return { text: 'Positive',  color: 'text-emerald-400', bg: 'bg-emerald-500/10 border-emerald-500/25' }
  if (score >= 0.58) return { text: 'Neutral+',  color: 'text-sky-400',     bg: 'bg-sky-500/10 border-sky-500/25' }
  if (score >= 0.42) return { text: 'Neutral',   color: 'text-slate-400',   bg: 'bg-slate-700/40 border-slate-600/40' }
  if (score >= 0.25) return { text: 'Neutral−',  color: 'text-amber-400',   bg: 'bg-amber-500/10 border-amber-500/25' }
  return                    { text: 'Negative',  color: 'text-red-400',     bg: 'bg-red-500/10 border-red-500/25' }
}

function SentimentBadge({ label, score, icon }: { label: string; score: number; icon: string }) {
  const cat = sentimentCategory(score)
  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[10px] font-semibold ${cat.bg} ${cat.color}`}
      title={`${label} sentiment: ${Math.round(score * 100)}/100`}
    >
      <span>{icon}</span>
      <span className="text-slate-400">{label}</span>
      <span>{cat.text}</span>
    </span>
  )
}
