import { TrendingUp, TrendingDown, AlertCircle, Calendar } from 'lucide-react'
import ScoreBadge from './ScoreBadge'
import type { Recommendation } from '../types'

interface Props {
  rec: Recommendation
  onClick: () => void
}

export default function StockCard({ rec, onClick }: Props) {
  const priceChange = rec.sma50 > rec.sma200 && rec.sma50 > 0

  return (
    <button
      onClick={onClick}
      className="w-full rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-left transition-all hover:border-slate-600 hover:bg-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500/50"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="text-base font-bold text-white">{rec.ticker}</span>
            {rec.is_overvalued && (
              <span className="rounded bg-orange-500/20 px-1.5 py-0.5 text-xs font-semibold text-orange-400 border border-orange-500/30">
                OVERVALUED
              </span>
            )}
            {rec.has_upcoming_earnings && (
              <span className="flex items-center gap-1 rounded bg-violet-500/20 px-1.5 py-0.5 text-xs font-semibold text-violet-400 border border-violet-500/30">
                <Calendar size={10} />
                Earnings
              </span>
            )}
          </div>
          <p className="mt-0.5 truncate text-sm text-slate-400">{rec.name}</p>
          <p className="text-xs text-slate-500">{rec.sector}</p>
        </div>
        <ScoreBadge score={rec.composite_score} recommendation={rec.recommendation} />
      </div>

      <div className="mt-3 grid grid-cols-4 gap-2 text-center">
        <Metric label="P/E" value={rec.pe_ttm > 0 ? rec.pe_ttm.toFixed(1) : 'N/A'} />
        <Metric label="P/S" value={rec.ps_ttm > 0 ? rec.ps_ttm.toFixed(1) : 'N/A'} />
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
            <span className={rec.golden_cross ? 'text-amber-400' : 'text-slate-500'}>
              {rec.golden_cross ? '✓ Golden' : '—'}
            </span>
          }
        />
      </div>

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

function Metric({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div>
      <p className="text-xs text-slate-500">{label}</p>
      <p className="text-xs font-semibold text-slate-300">{value}</p>
    </div>
  )
}
