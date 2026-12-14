import { Link } from 'react-router-dom'
import { useEffect, useState } from 'react'
import {
  Activity,
  BarChart2,
  Brain,
  Clock,
  Database,
  FileText,
  Globe,
  RefreshCw,
  Shield,
  TrendingUp,
  Zap,
} from 'lucide-react'
import { fetchStatus, type StatusData } from '../api/status'

function Section({ icon: Icon, title, children }: { icon: React.ElementType; title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-6">
      <div className="mb-4 flex items-center gap-3">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-500/20">
          <Icon size={16} className="text-indigo-400" />
        </div>
        <h2 className="text-base font-semibold text-white">{title}</h2>
      </div>
      <div className="space-y-3 text-sm text-slate-400 leading-relaxed">{children}</div>
    </div>
  )
}

function Row({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="flex items-start justify-between gap-4 border-b border-slate-800 py-2.5 last:border-0">
      <span className="text-slate-400 shrink-0">{label}</span>
      <div className="text-right">
        <span className="text-slate-200 font-medium tabular-nums">{value}</span>
        {sub && <div className="text-xs text-slate-500 mt-0.5">{sub}</div>}
      </div>
    </div>
  )
}

function Tag({ children, color = 'indigo' }: { children: React.ReactNode; color?: 'indigo' | 'emerald' | 'amber' | 'red' }) {
  const colors = {
    indigo: 'bg-indigo-500/20 text-indigo-300 border-indigo-500/30',
    emerald: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30',
    amber: 'bg-amber-500/20 text-amber-300 border-amber-500/30',
    red: 'bg-red-500/20 text-red-300 border-red-500/30',
  }
  return (
    <span className={`inline-block rounded border px-2 py-0.5 text-xs font-medium ${colors[color]}`}>
      {children}
    </span>
  )
}

function ago(iso: string | null): string {
  if (!iso) return 'Never'
  const diff = Date.now() - new Date(iso + (iso.endsWith('Z') ? '' : 'Z')).getTime()
  const m = Math.floor(diff / 60000)
  if (m < 1) return 'Just now'
  if (m < 60) return `${m}m ago`
  const h = Math.floor(m / 60)
  if (h < 24) return `${h}h ago`
  return `${Math.floor(h / 24)}d ago`
}

export default function About() {
  const [status, setStatus] = useState<StatusData | null>(null)

  useEffect(() => {
    fetchStatus().then(setStatus).catch(() => {})
  }, [])

  return (
    <div className="mx-auto max-w-4xl space-y-6 pb-12">
      {/* Hero */}
      <div className="rounded-xl border border-slate-800 bg-gradient-to-br from-slate-900 to-indigo-950/30 p-8">
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-black tracking-tight text-white">
              Plasius <span className="text-indigo-400">/ How it works</span>
            </h1>
            <p className="mt-2 max-w-2xl text-sm text-slate-400 leading-relaxed">
              Plasius is a fully automated emerging-stock intelligence platform. It scrapes, fetches,
              scores, and analyzes a universe of ~1,400 growth-oriented US equities around the clock —
              surfacing candidates before they become household names. Everything runs locally; your
              API keys never leave your machine.
            </p>
          </div>
          <Link to="/" className="shrink-0 text-xs text-slate-500 hover:text-slate-300 transition-colors ml-6 mt-1">
            ← Dashboard
          </Link>
        </div>
        <div className="mt-6 flex flex-wrap gap-2">
          <Tag color="emerald">Buy-and-hold focus</Tag>
          <Tag color="emerald">3–6 month horizon</Tag>
          <Tag color="indigo">~1,400 tickers</Tag>
          <Tag color="indigo">Free-tier APIs only</Tag>
          <Tag color="amber">AI-powered analysis</Tag>
          <Tag color="amber">Real-time alerts</Tag>
        </div>
      </div>

      {/* Two-column grid */}
      <div className="grid gap-6 lg:grid-cols-2">

        {/* Universe */}
        <Section icon={Globe} title="Stock Universe">
          <p>
            Plasius tracks <strong className="text-slate-200">~1,400 US growth equities</strong> sourced
            from multiple indices — explicitly avoiding mega-cap stocks that have dominated headlines
            for 5–10+ years (AAPL, MSFT, GOOGL, AMZN, NVDA).
          </p>
          <div className="mt-3 space-y-2">
            {[
              ['Russell 2000 Growth (IWO)', 'Small-cap discovery layer — the highest-potential tier'],
              ['Russell Midcap Growth (IWP)', 'Emerging leaders crossing from small to mid cap'],
              ['iShares sector ETFs', 'PAVE, SOXX, XBI, ITA, BLOK — thematic exposure'],
              ['Fallback JSON', '~1,400 curated tickers when ETF scrapes fail'],
              ['Your watchlist', 'Always included, regardless of exclusion rules'],
            ].map(([src, desc]) => (
              <div key={src} className="flex gap-2">
                <span className="mt-0.5 h-1.5 w-1.5 shrink-0 rounded-full bg-indigo-500" />
                <div>
                  <span className="text-slate-200">{src}</span>
                  <span className="text-slate-500"> — {desc}</span>
                </div>
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs text-slate-500">
            Universe is refreshed every day at 6:00 AM Budapest. New tickers are inserted immediately as
            placeholders; company names and sectors backfill in the background via Finnhub profile
            calls (~0.05 s between requests to stay within 55 calls/min).
          </p>
        </Section>

        {/* Scoring */}
        <Section icon={TrendingUp} title="Scoring Algorithm">
          <p>Every stock that has at least <strong className="text-slate-200">200 daily price bars</strong> (the minimum needed for SMA-200) receives a composite score:</p>

          <div className="mt-3 rounded-lg bg-slate-950 p-3 font-mono text-xs text-slate-300 space-y-1.5">
            <div>composite = <span className="text-indigo-400">0.35</span> × trend + <span className="text-amber-400">0.25</span> × valuation + <span className="text-emerald-400">0.25</span> × news + <span className="text-sky-400">0.15</span> × filing</div>
            <div className="mt-2 text-slate-500">— trend score —</div>
            <div>cross = days since SMA50 crossed above SMA200: ≤ 90 → 1.0, ≤ 252 → 0.65, ≤ 504 → 0.30, older → 0.10, none → 0</div>
            <div>slope = linear regression of SMA50 over 63 days, scaled −0.2 %/day → 0 … +0.5 %/day → 1</div>
            <div>trend = 0.5 × cross + 0.5 × slope</div>
            <div className="mt-2 text-slate-500">— valuation score —</div>
            <div>pe_score = 1 - pe_ttm / (2 × sector_pe_median)</div>
            <div>ps_score = 1 - ps_ttm / (2 × sector_ps_median)</div>
            <div>valuation = 0.6 × pe_score + 0.4 × ps_score</div>
            <div className="mt-2 text-slate-500">— news and filing scores —</div>
            <div>news = average MarketAux sentiment of the last 3 articles, −1…+1 → 0…1</div>
            <div>filing = Gemini SEC revenue trend: accelerating 0.9 · stable 0.6 · decelerating 0.3 · declining 0.1</div>
            <div className="mt-2 text-slate-500">— adjustments —</div>
            <div>earnings within 14 days → +0.05 bonus</div>
            <div>no fundamentals → cap at 0.64</div>
            <div>overvalued (PE {'>'} 2× or PS {'>'} 3×) → cap at 0.45</div>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
            {[
              ['≥ 0.75', 'Strong Buy', 'emerald'],
              ['0.55 – 0.74', 'Buy', 'indigo'],
              ['0.40 – 0.54', 'Watch', 'amber'],
              ['< 0.40', 'Not Recommended', 'red'],
            ].map(([range, label, color]) => (
              <div key={label} className="flex items-center gap-2 rounded bg-slate-800/60 px-2 py-1.5">
                <Tag color={color as 'emerald' | 'indigo' | 'amber' | 'red'}>{label}</Tag>
                <span className="text-slate-500">{range}</span>
              </div>
            ))}
          </div>
          <p className="mt-2 text-xs text-slate-500">
            Stocks with no fundamentals yet get a valuation score of 0.4 and are capped below Strong Buy,
            so they still appear ranked while yfinance data loads over the 2-day rotation. Missing news
            or filing summaries count as neutral (0.5).
          </p>
        </Section>
      </div>

      {/* Background jobs */}
      <Section icon={Clock} title="Background Jobs & Refresh Rates">
        <p>APScheduler runs all jobs inside the same Python process — no separate workers needed.</p>
        <div className="mt-3 divide-y divide-slate-800 rounded-lg border border-slate-800 overflow-hidden">
          {[
            ['refresh_universe', 'Daily 6:00 AM Budapest', 'Scrapes Nasdaq-100 + iShares ETF CSV files, merges with fallback JSON, inserts new tickers, backfills profiles'],
            ['fetch_earnings', 'Daily 6:30 AM Budapest', 'Single Finnhub call for 60-day earnings calendar window; flags stocks with upcoming events for score bonus'],
            ['fetch_fundamentals', 'Daily 7:00 AM Budapest', 'yfinance P/E TTM, P/S TTM, sector medians (computed locally from all rows). Watchlist stocks refresh every day; others split 50/50 across 2 days'],
            ['fetch_filings', 'Daily 8:00 AM Budapest', 'SEC EDGAR 10-K & 10-Q; deduplicates by accession number so re-runs never re-fetch the same filing'],
            ['fetch_ohlcv', 'Every 30 min', 'yfinance batch download (50 tickers/batch, 2-year history) — free, no rate limits. Triggers score recompute when done'],
            ['compute_scores', 'Every 4 hours + after OHLCV', 'Pure local computation — pandas rolling SMA + manual least-squares slope. No API calls'],
            ['fetch_news', 'Every 6 hours', 'MarketAux batches up to 30 tickers per API call (~10 calls/run). Stores sentiment & relevance scores'],
            ['evaluate_alerts', 'Every 2 minutes', 'DB-only checks: earnings live window, FOMC window, breaking news in last 15 min. No API calls'],
            ['run_ai_analysis', 'Sundays 2:00 AM Budapest', 'Gemini deep-dive on top 20 picks: bull/bear thesis, catalysts, risks. Rate-limited to once per 24 h per ticker on-demand too'],
          ].map(([job, schedule, desc]) => (
            <div key={job} className="flex gap-4 px-3 py-2.5 hover:bg-slate-800/30 transition-colors">
              <div className="w-40 shrink-0">
                <div className="font-mono text-xs text-indigo-400">{job}</div>
                <div className="text-xs text-slate-500 mt-0.5">{schedule}</div>
              </div>
              <p className="text-xs text-slate-400 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </Section>

      {/* API usage */}
      <Section icon={Database} title="API Usage & Rate Limits">
        <p>All integrations run on free-tier plans. Plasius tracks daily and per-minute budgets in SQLite to never exceed limits.</p>
        <div className="mt-3 rounded-lg border border-slate-800 overflow-hidden divide-y divide-slate-800">
          {[
            {
              api: 'yfinance',
              limit: 'Unlimited',
              used: 'OHLCV history (2y, daily), every 30 min',
              detail: '50-ticker batches via yf.download(). Threaded, auto-adjust for splits/dividends.',
              color: 'emerald' as const,
            },
            {
              api: 'Finnhub',
              limit: '55 calls / min',
              used: 'Quotes, profiles, earnings calendar, news',
              detail: 'TokenBucket limiter (55 tokens/min). Used mainly for profiles during universe refresh and real-time quotes on stock detail page.',
              color: 'indigo' as const,
            },
            {
              api: 'yfinance (fundamentals)',
              limit: 'Unlimited',
              used: 'P/E TTM, P/S TTM, P/B, gross margin per ticker',
              detail: 'Ticker.info fetched synchronously in a thread executor. Watchlist stocks every day; rest in 50/50 rotation across 2 days. Sector medians recomputed locally after each run.',
              color: 'emerald' as const,
            },
            {
              api: 'SEC EDGAR',
              limit: '10 req / sec (free)',
              used: '10-K and 10-Q filing text',
              detail: 'TokenBucket at 8 req/s (conservative). No API key required. Only new accession numbers are fetched; re-runs are fully deduplicated.',
              color: 'indigo' as const,
            },
            {
              api: 'MarketAux',
              limit: '100 calls / day',
              used: 'News with sentiment + relevance scores',
              detail: '30 tickers per call, 4 runs/day ≈ 40 calls/day total. Sentiment score drives red alert banner for breaking negative news.',
              color: 'amber' as const,
            },
            {
              api: 'Google Gemini',
              limit: '15 RPM, 1M tokens / day (free)',
              used: 'Filing summaries, bull/bear thesis',
              detail: 'Model: gemini-1.5-flash. Server-side 24 h per-ticker cooldown on the on-demand endpoint. Weekly batch covers top 20 picks on Sunday nights.',
              color: 'amber' as const,
            },
          ].map(({ api, limit, used, detail, color }) => (
            <div key={api} className="px-3 py-3">
              <div className="flex items-center justify-between">
                <span className="font-medium text-slate-200 text-sm">{api}</span>
                <Tag color={color}>{limit}</Tag>
              </div>
              <p className="mt-1 text-xs text-slate-400">{used}</p>
              <p className="mt-1 text-xs text-slate-500">{detail}</p>
            </div>
          ))}
        </div>
      </Section>

      {/* Real-time */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Section icon={Zap} title="Real-Time & WebSocket">
          <p>
            A persistent WebSocket at <span className="font-mono text-xs text-indigo-300">/ws</span> pushes
            events to all connected browser tabs without polling.
          </p>
          <div className="mt-3 space-y-3">
            {[
              ['Alert messages', 'New red banner triggers broadcast immediately when evaluate_alerts detects a live event'],
              ['Score updates', 'After each OHLCV + compute_scores run, updated scores can be pushed to refresh the dashboard'],
              ['Auto-reconnect', 'Exponential backoff (1 s → 30 s max) on disconnect — survives backend restarts'],
            ].map(([title, desc]) => (
              <div key={title} className="rounded-lg bg-slate-800/50 px-3 py-2.5">
                <div className="text-xs font-medium text-slate-200">{title}</div>
                <div className="mt-0.5 text-xs text-slate-500">{desc}</div>
              </div>
            ))}
          </div>
        </Section>

        <Section icon={Activity} title="Red Alert Banner">
          <p>
            The alert banner fires when any of three conditions are detected during the
            2-minute evaluation cycle:
          </p>
          <div className="mt-3 space-y-2">
            {[
              ['Earnings live', 'red', 'Report date = today AND time is in BMO window (7:30–9:45 AM Budapest) or AMC window (4:00–6:30 PM Budapest)'],
              ['FOMC live', 'red', 'Today is a scheduled Fed meeting AND time is 1:45–3:30 PM Budapest (announcement + presser)'],
              ['Breaking news', 'amber', 'A news item for a recommended stock was stored < 15 min ago AND sentiment < −0.4 OR relevance > 0.85'],
            ].map(([title, color, desc]) => (
              <div key={title} className="flex gap-2.5">
                <Tag color={color as 'red' | 'amber'}>{title}</Tag>
                <span className="text-xs text-slate-500 leading-relaxed">{desc}</span>
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs text-slate-500">
            Banners are dismissible and won't re-appear for the same (ticker, type, day) tuple
            once dismissed. They auto-expire: 4 h for earnings/FOMC, 1 h for news.
          </p>
        </Section>

        <Section icon={FileText} title="SEC Filings & AI Summaries">
          <p>
            Plasius fetches 10-K and 10-Q filings directly from{' '}
            <span className="font-mono text-xs text-indigo-300">data.sec.gov</span> — no
            subscription required. The pipeline:
          </p>
          <ol className="mt-3 list-none space-y-2">
            {[
              'CIK lookup from EDGAR company_tickers.json (local, cached)',
              'Fetch recent submissions; filter for 10-K / 10-Q by accession number',
              'Download full filing HTML → strip tags → extract Items 1, 1A, 7 via regex',
              'Pre-processed text (≤ 60K chars) sent to Gemini for structured JSON summary',
              'Summary fields: summary, key_risks, revenue_trend, guidance, investment_relevance',
            ].map((step, i) => (
              <li key={i} className="flex gap-2.5">
                <span className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-indigo-500/20 text-xs font-bold text-indigo-400">{i + 1}</span>
                <span className="text-xs text-slate-400 leading-relaxed">{step}</span>
              </li>
            ))}
          </ol>
        </Section>

        <Section icon={Brain} title="AI Analysis (Gemini)">
          <p>
            The on-demand endpoint <span className="font-mono text-xs text-indigo-300">POST /api/analysis/&#123;ticker&#125;</span> and
            the weekly batch job both use{' '}
            <strong className="text-slate-200">gemini-2.0-flash</strong> to produce a structured
            bull/bear report:
          </p>
          <div className="mt-3 rounded-lg bg-slate-950 p-3 font-mono text-xs text-slate-400 space-y-0.5">
            <div><span className="text-indigo-400">bull_case</span> <span className="text-slate-600">string</span></div>
            <div><span className="text-indigo-400">bear_case</span> <span className="text-slate-600">string</span></div>
            <div><span className="text-indigo-400">thesis</span> <span className="text-slate-600">string</span></div>
            <div><span className="text-indigo-400">key_catalysts</span> <span className="text-slate-600">list[str]</span></div>
            <div><span className="text-indigo-400">key_risks</span> <span className="text-slate-600">list[str]</span></div>
            <div><span className="text-indigo-400">time_horizon</span> <span className="text-slate-600">string</span></div>
            <div><span className="text-indigo-400">confidence</span> <span className="text-slate-600">low | medium | high</span></div>
          </div>
          <p className="mt-3 text-xs text-slate-500">
            The prompt frames the analyst as covering <em>emerging / less-mainstream companies</em> with
            a 3–6 month buy-and-hold lens. Inputs: ticker, sector, P/E, P/S, trend description,
            recent headlines, and filing summary if available.
          </p>
        </Section>
      </div>

      {/* Tech stack */}
      <Section icon={Shield} title="Tech Stack & Architecture">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">Backend</p>
            {[
              ['FastAPI + uvicorn', 'Async HTTP + WebSocket server'],
              ['SQLAlchemy + PostgreSQL', 'Production DB; SQLite for local dev'],
              ['APScheduler', 'AsyncIOScheduler, all jobs in one process'],
              ['pandas', 'SMA computation, local, no API'],
              ['yfinance', 'OHLCV history + P/E, P/S, sector info'],
              ['httpx', 'Async HTTP client for all API calls'],
            ].map(([pkg, desc]) => (
              <div key={pkg} className="flex justify-between border-b border-slate-800 py-1.5 text-xs last:border-0">
                <span className="font-mono text-slate-300">{pkg}</span>
                <span className="text-slate-500">{desc}</span>
              </div>
            ))}
          </div>
          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">Frontend</p>
            {[
              ['React + Vite + TypeScript', 'SPA scaffold'],
              ['Tailwind CSS', 'Utility-first styling'],
              ['Lightweight Charts v4', 'Candlestick + SMA overlays'],
              ['Zustand', 'Alert banner state'],
              ['Axios', 'REST API calls'],
              ['React Router', 'Dashboard ↔ StockDetail routing'],
            ].map(([pkg, desc]) => (
              <div key={pkg} className="flex justify-between border-b border-slate-800 py-1.5 text-xs last:border-0">
                <span className="font-mono text-slate-300">{pkg}</span>
                <span className="text-slate-500">{desc}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="mt-4 rounded-lg bg-slate-800/50 px-3 py-2.5 text-xs text-slate-400">
          <strong className="text-slate-200">Data flow:</strong> yfinance / Finnhub / EDGAR / MarketAux / Gemini
          → Python jobs → PostgreSQL → FastAPI routers → React UI + WebSocket push → Zustand alert store → banner
        </div>
      </Section>

      {/* Quick stats */}
      <Section icon={BarChart2} title="At a Glance">
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {[
            ['~1,400', 'Tickers tracked'],
            ['200 bars', 'Min bars to score (≈ 1 yr)'],
            ['Every 30 min', 'Price refresh'],
            ['Every 4 h', 'Score recompute'],
            ['Every 2 min', 'Alert evaluation'],
            ['0 extra cost', 'All free-tier APIs'],
          ].map(([val, label]) => (
            <div key={label} className="rounded-lg border border-slate-800 bg-slate-800/30 p-3 text-center">
              <div className="text-lg font-bold text-indigo-400 tabular-nums">{val}</div>
              <div className="mt-0.5 text-xs text-slate-500">{label}</div>
            </div>
          ))}
        </div>
      </Section>

      {/* Live DB status */}
      <Section icon={Activity} title="Live Data Status">
        {status ? (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {[
                { label: 'Stocks', value: status.stocks.toLocaleString() },
                { label: 'Price bars', value: status.price_bars.toLocaleString() },
                { label: 'Scored', value: status.scored.toLocaleString() },
                { label: 'News items', value: status.news_items.toLocaleString() },
              ].map(({ label, value }) => (
                <div key={label} className="rounded-lg border border-slate-800 bg-slate-800/30 p-3 text-center">
                  <div className="text-lg font-bold text-emerald-400 tabular-nums">{value}</div>
                  <div className="mt-0.5 text-xs text-slate-500">{label}</div>
                </div>
              ))}
            </div>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 text-xs">
              {[
                { label: 'Last scored', value: ago(status.last_scored_at) },
                { label: 'Last price bar', value: ago(status.last_price_bar) },
                { label: 'Last fundamentals', value: ago(status.last_fundamentals_at) },
                { label: 'Last news', value: ago(status.last_news_at) },
              ].map(({ label, value }) => (
                <div key={label} className="rounded-lg bg-slate-800/50 px-3 py-2">
                  <p className="text-slate-500">{label}</p>
                  <p className="font-semibold text-slate-300">{value}</p>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-500">Loading…</p>
        )}
      </Section>
    </div>
  )
}
