import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Star, StarOff, Loader2, Calendar } from 'lucide-react'
import { format, parseISO } from 'date-fns'
import PriceChart from '../components/PriceChart'
import NewsFeed from '../components/NewsFeed'
import FilingSummary from '../components/FilingSummary'
import AIAnalysisPanel from '../components/AIAnalysisPanel'
import ScoreBadge from '../components/ScoreBadge'
import { fetchChart } from '../api/stocks'
import { fetchNews } from '../api/news'
import { fetchFilings } from '../api/filings'
import { fetchAnalysis } from '../api/analysis'
import { addToWatchlist, removeFromWatchlist } from '../api/stocks'
import client from '../api/client'
import type { ChartData, NewsItem, Filing, Recommendation, AIAnalysis } from '../types'

type Resolution = 'D' | 'W' | 'M'

function fmtCap(cap: number): string {
  if (cap >= 1e12) return `$${(cap / 1e12).toFixed(1)}T`
  if (cap >= 1e9)  return `$${(cap / 1e9).toFixed(1)}B`
  if (cap >= 1e6)  return `$${(cap / 1e6).toFixed(0)}M`
  return `$${cap.toFixed(0)}`
}

function sentimentCategory(score: number) {
  if (score >= 0.75) return { text: 'Positive',  color: 'text-emerald-400', bg: 'border-emerald-800/40 bg-emerald-950/20' }
  if (score >= 0.58) return { text: 'Neutral+',  color: 'text-sky-400',     bg: 'border-sky-800/40 bg-sky-950/20' }
  if (score >= 0.42) return { text: 'Neutral',   color: 'text-slate-400',   bg: 'border-slate-700/60 bg-slate-900/40' }
  if (score >= 0.25) return { text: 'Neutral−',  color: 'text-amber-400',   bg: 'border-amber-800/40 bg-amber-950/20' }
  return                    { text: 'Negative',  color: 'text-red-400',     bg: 'border-red-800/40 bg-red-950/20' }
}

function SentimentTile({ label, score, icon }: { label: string; score: number; icon: string }) {
  const cat = sentimentCategory(score)
  return (
    <div className={`flex items-center gap-2 rounded-lg border px-3 py-2 ${cat.bg}`}>
      <span className="text-sm">{icon}</span>
      <div>
        <p className="text-xs text-slate-500">{label}</p>
        <p className={`text-sm font-semibold ${cat.color}`}>{cat.text}</p>
      </div>
      <span className="ml-auto text-xs text-slate-600">{Math.round(score * 100)}</span>
    </div>
  )
}

function peCategory(pe: number) {
  if (pe <= 0)  return null
  if (pe < 15)  return { text: 'value',     color: 'text-emerald-400' }
  if (pe < 25)  return { text: 'fair',      color: 'text-sky-400' }
  if (pe < 40)  return { text: 'growth',    color: 'text-amber-400' }
  if (pe < 80)  return { text: 'pricey',    color: 'text-orange-400' }
  return          { text: 'expensive', color: 'text-red-400' }
}

function psCategory(ps: number) {
  if (ps <= 0)  return null
  if (ps < 1)   return { text: 'cheap',  color: 'text-emerald-400' }
  if (ps < 3)   return { text: 'fair',   color: 'text-sky-400' }
  if (ps < 8)   return { text: 'pricey', color: 'text-orange-400' }
  return          { text: 'rich',    color: 'text-red-400' }
}

export default function StockDetail() {
  const { ticker } = useParams<{ ticker: string }>()
  const navigate = useNavigate()
  const t = ticker?.toUpperCase() ?? ''

  const [chart, setChart] = useState<ChartData | null>(null)
  const [news, setNews] = useState<NewsItem[]>([])
  const [filings, setFilings] = useState<Filing[]>([])
  const [rec, setRec] = useState<Recommendation | null>(null)
  const [cachedAnalysis, setCachedAnalysis] = useState<AIAnalysis | null>(null)
  const [resolution, setResolution] = useState<Resolution>('D')
  const [activeTab, setActiveTab] = useState<'news' | 'filings' | 'ai'>('news')
  const [inWatchlist, setInWatchlist] = useState(false)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!t) return
    setLoading(true)
    Promise.all([
      fetchChart(t, resolution).catch(() => null),
      fetchNews(t, 30).catch(() => []),
      fetchFilings(t).catch(() => []),
      client.get<Recommendation>(`/recommendations/${t}`).then((r) => r.data).catch(() => null),
      fetchAnalysis(t),
    ]).then(([c, n, f, rec, analysis]) => {
      setChart(c)
      setNews(n as NewsItem[])
      setFilings(f as Filing[])
      const r = rec as Recommendation | null
      setRec(r)
      setInWatchlist(r?.in_watchlist ?? false)
      setCachedAnalysis(analysis)
      setLoading(false)
    })
  }, [t, resolution])

  const toggleWatchlist = async () => {
    try {
      if (inWatchlist) {
        await removeFromWatchlist(t)
        setInWatchlist(false)
      } else {
        await addToWatchlist(t)
        setInWatchlist(true)
      }
    } catch {}
  }

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center">
        <Loader2 size={28} className="animate-spin text-slate-500" />
      </div>
    )
  }

  return (
    <div className="space-y-4 overflow-y-auto pb-8">
      {/* Header */}
      <div className="flex items-center gap-3">
        <button onClick={() => navigate(-1)} className="text-slate-400 hover:text-white transition-colors">
          <ArrowLeft size={18} />
        </button>
        <div className="flex-1">
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-white">{t}</h1>
            {rec && <ScoreBadge score={rec.composite_score} recommendation={rec.recommendation} />}
          </div>
          {rec && (
            <div className="space-y-1">
              <p className="text-sm text-slate-400">{rec.name} · {rec.sector}</p>
              <div className="flex items-center gap-1.5 flex-wrap">
                {rec.market_cap > 0 && (
                  <span className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-800/60 px-2 py-0.5 text-xs font-semibold text-slate-300">
                    Cap <span className="text-white">{fmtCap(rec.market_cap)}</span>
                  </span>
                )}
                <span className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-semibold ${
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
          )}
        </div>
        <button
          onClick={toggleWatchlist}
          className="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-sm text-slate-300 hover:text-white transition-colors"
        >
          {inWatchlist ? <StarOff size={14} /> : <Star size={14} />}
          {inWatchlist ? 'Unwatch' : 'Watch'}
        </button>
      </div>

      {/* Metrics strip */}
      {rec && (
        <>
          <div className="grid grid-cols-3 gap-2 sm:grid-cols-6">
            {[
              { label: 'P/E TTM', value: rec.pe_ttm > 0 ? rec.pe_ttm.toFixed(1) : 'N/A', sub: peCategory(rec.pe_ttm) },
              { label: 'P/S TTM', value: rec.ps_ttm > 0 ? rec.ps_ttm.toFixed(1) : 'N/A', sub: psCategory(rec.ps_ttm) },
              { label: 'SMA50', value: rec.sma50 > 0 ? `$${rec.sma50.toFixed(2)}` : 'N/A' },
              { label: 'SMA200', value: rec.sma200 > 0 ? `$${rec.sma200.toFixed(2)}` : 'N/A' },
              { label: 'Trend', value: rec.is_trending_up ? '↑ Rising' : '→ Flat', color: rec.is_trending_up ? 'text-emerald-400' : 'text-slate-400' },
              {
                label: 'Cross',
                value: rec.golden_cross
                  ? rec.golden_cross_days <= 90
                    ? `✓ ${rec.golden_cross_days}d ago`
                    : `✓ ${Math.round(rec.golden_cross_days / 21)}mo ago`
                  : '—',
                color: rec.golden_cross
                  ? rec.golden_cross_days <= 90 ? 'text-amber-300' : 'text-amber-500'
                  : 'text-slate-500',
              },
            ].map((m) => (
              <div key={m.label} className="rounded-lg bg-slate-900/60 border border-slate-800 p-3 text-center">
                <p className="text-xs text-slate-500">{m.label}</p>
                <p className={`text-sm font-semibold mt-0.5 ${m.color ?? 'text-white'}`}>{m.value}</p>
                {'sub' in m && m.sub && (
                  <p className={`text-[10px] font-medium mt-0.5 ${m.sub.color}`}>{m.sub.text}</p>
                )}
              </div>
            ))}
          </div>
          {/* Sentiment row */}
          <div className="flex gap-2 flex-wrap">
            <SentimentTile label="Media sentiment" score={rec.news_score} icon="📰" />
            <SentimentTile label="Filing sentiment" score={rec.filing_score} icon="📄" />
          </div>
        </>
      )}

      {/* Earnings banner */}
      {rec?.has_upcoming_earnings && rec.earnings_date && (
        <div className="flex items-center gap-3 rounded-lg border border-violet-800/40 bg-violet-950/30 px-4 py-2.5">
          <Calendar size={14} className="text-violet-400 flex-shrink-0" />
          <div className="text-sm">
            <span className="font-semibold text-violet-300">Earnings report: </span>
            <span className="text-slate-300">
              {format(parseISO(rec.earnings_date), 'MMMM d, yyyy')}
            </span>
            {rec.earnings_time && rec.earnings_time !== 'TNS' && (
              <span className="ml-2 text-xs text-slate-500">
                {rec.earnings_time === 'BMO' ? '· Pre-market' : rec.earnings_time === 'AMC' ? '· After-hours' : ''}
              </span>
            )}
          </div>
        </div>
      )}

      {/* Chart */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-white">Price Chart</h3>
          <div className="flex gap-1">
            {(['D', 'W', 'M'] as Resolution[]).map((r) => (
              <button
                key={r}
                onClick={() => setResolution(r)}
                className={`rounded px-2.5 py-1 text-xs font-semibold transition-colors ${
                  resolution === r ? 'bg-brand-600 text-white' : 'text-slate-400 hover:text-white'
                }`}
              >
                {r === 'D' ? 'Daily' : r === 'W' ? 'Weekly' : 'Monthly'}
              </button>
            ))}
          </div>
        </div>
        {chart ? (
          <PriceChart data={chart} />
        ) : (
          <div className="h-48 flex items-center justify-center text-sm text-slate-500">
            No chart data available yet.
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
        <div className="mb-4 flex gap-1 border-b border-slate-800 pb-3">
          {(['news', 'filings', 'ai'] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold capitalize transition-colors ${
                activeTab === tab ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              {tab === 'ai' ? 'AI Deep Dive' : tab === 'filings' ? 'SEC Filings' : 'News'}
            </button>
          ))}
        </div>
        {activeTab === 'news' && <NewsFeed items={news} />}
        {activeTab === 'filings' && <FilingSummary filings={filings} />}
        {activeTab === 'ai' && <AIAnalysisPanel ticker={t} initialAnalysis={cachedAnalysis} />}
      </div>
    </div>
  )
}
