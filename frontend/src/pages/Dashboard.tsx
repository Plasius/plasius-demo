import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus, BarChart3, CalendarDays } from 'lucide-react'
import StockCard from '../components/StockCard'
import EventCalendar from '../components/EventCalendar'
import { fetchRecommendations } from '../api/recommendations'
import { fetchEvents } from '../api/events'
import { fetchStatus, type StatusData } from '../api/status'
import { addToWatchlist } from '../api/stocks'
import type { Recommendation, EventsData } from '../types'

const REC_TABS = [
  { key: '', label: 'All' },
  { key: 'strong_buy', label: 'Strong Buy' },
  { key: 'buy', label: 'Buy' },
  { key: 'watch', label: 'Watch' },
] as const

export default function Dashboard() {
  const navigate = useNavigate()
  const [recs, setRecs] = useState<Recommendation[]>([])
  const [events, setEvents] = useState<EventsData>({ earnings: [], fomc: [] })
  const [status, setStatus] = useState<StatusData | null>(null)
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState<string>('')
  const [watchInput, setWatchInput] = useState('')
  const [addingTicker, setAddingTicker] = useState(false)
  const [showEvents, setShowEvents] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [r, e, s] = await Promise.all([
        fetchRecommendations(50),
        fetchEvents(30),
        fetchStatus().catch(() => null),
      ])
      setRecs(r)
      setEvents(e)
      setStatus(s)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
    const interval = setInterval(load, 5 * 60 * 1000)
    return () => clearInterval(interval)
  }, [load])

  const filtered = tab ? recs.filter((r) => r.recommendation === tab) : recs

  const handleAddWatchlist = async () => {
    const ticker = watchInput.trim().toUpperCase()
    if (!ticker) return
    setAddingTicker(true)
    try {
      await addToWatchlist(ticker)
      setWatchInput('')
      setTimeout(load, 2000)
    } catch {
      // silently fail — stock may not exist
    } finally {
      setAddingTicker(false)
    }
  }

  return (
    <div className="flex h-full gap-4 lg:gap-6">
      {/* Left: Recommendations */}
      <div className="flex-1 min-w-0 flex flex-col">
        <div className="mb-3 flex items-center justify-between gap-2">
          <div className="min-w-0">
            <h1 className="text-lg font-bold text-white sm:text-xl">Recommendations</h1>
            <p className="text-xs text-slate-500 mt-0.5 hidden sm:block">
              {filtered.length} stock{filtered.length !== 1 ? 's' : ''} · Updated every 4h
            </p>
          </div>
          <div className="flex items-center gap-2 flex-shrink-0">
            {/* Events toggle — mobile only */}
            <button
              onClick={() => setShowEvents((v) => !v)}
              className="lg:hidden flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs text-slate-400 hover:text-white"
            >
              <CalendarDays size={13} />
              Events
            </button>
            {/* Watchlist quick-add */}
            <div className="flex items-center rounded-lg border border-slate-700 bg-slate-800 overflow-hidden">
              <input
                value={watchInput}
                onChange={(e) => setWatchInput(e.target.value.toUpperCase())}
                onKeyDown={(e) => e.key === 'Enter' && handleAddWatchlist()}
                placeholder="Add ticker…"
                className="w-24 sm:w-28 bg-transparent px-3 py-1.5 text-xs text-white placeholder-slate-500 outline-none"
                maxLength={6}
              />
              <button
                onClick={handleAddWatchlist}
                disabled={addingTicker || !watchInput}
                className="border-l border-slate-700 px-2.5 py-1.5 text-slate-400 hover:text-white disabled:opacity-40"
              >
                <Plus size={14} />
              </button>
            </div>
          </div>
        </div>

        {/* Stats strip */}
        {status && (
          <div className="mb-3 flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-900/60 px-4 py-2 text-xs overflow-x-auto">
            <span className="flex-shrink-0 font-semibold text-slate-400">Coverage</span>
            <span className="flex-shrink-0 text-slate-500">·</span>
            <Stat label="stocks tracked" value={status.stocks.toLocaleString()} />
            <span className="flex-shrink-0 text-slate-700">|</span>
            <Stat label="scored" value={status.scored.toLocaleString()} color="text-indigo-400" />
            <span className="flex-shrink-0 text-slate-700">|</span>
            <Stat label="price bars" value={status.price_bars.toLocaleString()} />
            <span className="flex-shrink-0 text-slate-700">|</span>
            <Stat label="earnings events" value={status.earnings_events.toLocaleString()} />
          </div>
        )}

        {/* Tabs */}
        <div className="mb-3 flex gap-1 overflow-x-auto pb-0.5">
          {REC_TABS.map((t) => (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`flex-shrink-0 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                tab === t.key
                  ? 'bg-brand-600 text-white'
                  : 'text-slate-400 hover:text-white hover:bg-slate-800'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* Mobile events overlay */}
        {showEvents && (
          <div className="lg:hidden mb-3 rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Upcoming Events</h3>
              <button onClick={() => setShowEvents(false)} className="text-slate-500 hover:text-white text-xs">✕</button>
            </div>
            <EventCalendar events={events} />
          </div>
        )}

        {/* List */}
        {loading && recs.length === 0 ? (
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center">
              <BarChart3 size={32} className="mx-auto mb-3 text-slate-600 animate-pulse" />
              <p className="text-sm text-slate-500">Loading recommendations…</p>
              <p className="text-xs text-slate-600 mt-1">First run may take a few minutes while data is fetched</p>
            </div>
          </div>
        ) : filtered.length === 0 ? (
          <div className="flex-1 flex items-center justify-center">
            <p className="text-sm text-slate-500">No stocks match this filter yet.</p>
          </div>
        ) : (
          <div className="flex-1 overflow-y-auto grid grid-cols-1 gap-2 pr-1 sm:grid-cols-2 xl:grid-cols-2">
            {filtered.map((rec) => (
              <StockCard
                key={rec.ticker}
                rec={rec}
                onClick={() => navigate(`/stock/${rec.ticker}`)}
              />
            ))}
          </div>
        )}
      </div>

      {/* Right: Events — desktop only */}
      <div className="hidden lg:flex w-72 xl:w-80 flex-shrink-0 flex-col">
        <div className="mb-3">
          <h2 className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Upcoming Events</h2>
        </div>
        <div className="flex-1 overflow-y-auto rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <EventCalendar events={events} />
        </div>
      </div>
    </div>
  )
}

function Stat({ label, value, color = 'text-white' }: { label: string; value: string; color?: string }) {
  return (
    <span className="flex-shrink-0 flex items-baseline gap-1">
      <span className={`font-bold tabular-nums ${color}`}>{value}</span>
      <span className="text-slate-500">{label}</span>
    </span>
  )
}
