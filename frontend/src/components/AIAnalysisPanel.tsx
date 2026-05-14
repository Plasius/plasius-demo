import { useState } from 'react'
import { Brain, TrendingUp, TrendingDown, Loader2 } from 'lucide-react'
import type { AIAnalysis } from '../types'
import { runAnalysis } from '../api/analysis'

interface Props {
  ticker: string
  initialAnalysis?: AIAnalysis | null
}

const CONFIDENCE_COLORS = {
  high: 'text-emerald-400 bg-emerald-400/10',
  medium: 'text-amber-400 bg-amber-400/10',
  low: 'text-slate-400 bg-slate-700/40',
}

export default function AIAnalysisPanel({ ticker, initialAnalysis }: Props) {
  const [analysis, setAnalysis] = useState<AIAnalysis | null>(initialAnalysis ?? null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleRun = async () => {
    setLoading(true)
    setError(null)
    try {
      const result = await runAnalysis(ticker)
      setAnalysis(result)
    } catch (e: unknown) {
      const msg = (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setError(msg ?? 'Analysis failed. Check your Gemini API key.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-300">
          <Brain size={14} className="text-violet-400" />
          AI Analysis
        </h3>
        {!analysis && (
          <button
            onClick={handleRun}
            disabled={loading}
            className="flex items-center gap-1.5 rounded-lg bg-violet-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-violet-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? <Loader2 size={12} className="animate-spin" /> : null}
            {loading ? 'Analyzing…' : 'Run Analysis'}
          </button>
        )}
      </div>

      {error && (
        <div className="rounded-lg bg-red-900/20 border border-red-800/30 p-3 text-sm text-red-400">
          {error}
        </div>
      )}

      {analysis ? (
        <div className="space-y-3">
          {analysis.thesis && (
            <div className="rounded-lg bg-slate-800/60 border border-slate-700/50 p-3">
              <p className="text-sm text-slate-200 font-medium leading-relaxed">{analysis.thesis}</p>
              <div className="mt-2 flex items-center gap-2">
                <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${CONFIDENCE_COLORS[analysis.confidence]}`}>
                  {analysis.confidence} confidence
                </span>
                <span className="text-xs text-slate-500">{analysis.time_horizon} horizon</span>
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="rounded-lg bg-emerald-900/20 border border-emerald-800/30 p-3">
              <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-emerald-400">
                <TrendingUp size={12} />
                Bull Case
              </p>
              <p className="text-sm text-slate-300 leading-relaxed">{analysis.bull_case}</p>
            </div>
            <div className="rounded-lg bg-red-900/20 border border-red-800/30 p-3">
              <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-red-400">
                <TrendingDown size={12} />
                Bear Case
              </p>
              <p className="text-sm text-slate-300 leading-relaxed">{analysis.bear_case}</p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Catalysts</p>
              <ul className="space-y-1">
                {analysis.key_catalysts.map((c, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-slate-400">
                    <span className="mt-1.5 flex-shrink-0 h-1.5 w-1.5 rounded-full bg-emerald-500" />
                    {c}
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">Risks</p>
              <ul className="space-y-1">
                {analysis.key_risks.map((r, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-slate-400">
                    <span className="mt-1.5 flex-shrink-0 h-1.5 w-1.5 rounded-full bg-red-500" />
                    {r}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      ) : !loading && (
        <div className="rounded-lg border border-dashed border-slate-700 p-6 text-center">
          <Brain size={24} className="mx-auto mb-2 text-slate-600" />
          <p className="text-sm text-slate-500">
            Click "Run Analysis" to generate a bull/bear deep-dive using Gemini AI.
          </p>
          <p className="mt-1 text-xs text-slate-600">Rate limited to once per 24h per stock.</p>
        </div>
      )}
    </div>
  )
}
