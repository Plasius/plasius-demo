# Plasius — Project Handoff

_Last updated: 2026-05-14_

---

## What This Is

**Plasius** is a full-stack US stock recommendation system focused on emerging / less-discovered growth companies — the kind that haven't been mainstream investment names for 5–10+ years. Target user: buy-and-hold investor with a 3–6 month horizon looking for stocks before they become household names.

Examples of the type of stocks targeted: STRL, MU (AI-memory phase), MSTR, small-cap growth plays.

---

## Infrastructure

| Component | Details |
|-----------|---------|
| **EC2** | `your-server.example.com` — ARM t4g.small (1.8 GB RAM), Ubuntu |
| **SSH key** | `~/.ssh/your-key.pem` (RSA) |
| **App dir** | `/opt/plasius/` |
| **Service** | `plasius-backend.service` (systemd) — FastAPI + APScheduler |
| **Frontend** | Served by nginx from `/opt/plasius/frontend/dist/` |
| **DB** | SQLite at `/opt/plasius/plasius.db` (WAL mode) |
| **Python env** | `/opt/plasius/venv/` |
| **GitHub** | `https://github.com/Plasius/plasius.git` (private) |

### SSH / Deploy
```bash
ssh -i ~/.ssh/your-key.pem ubuntu@your-server.example.com
```

### Deploy after local changes
```bash
# Backend files
rsync -az -e "ssh -i ~/.ssh/your-key.pem" backend/ ubuntu@ec2-...:/opt/plasius/backend/

# Frontend — build first, then sync dist
cd frontend && npm run build
rsync -az -e "ssh -i ~/.ssh/your-key.pem" frontend/dist/ ubuntu@ec2-...:/opt/plasius/frontend/dist/

# Restart backend
ssh -i ~/.ssh/your-key.pem ubuntu@... "sudo systemctl restart plasius-backend"
```

### Useful EC2 commands
```bash
systemctl status plasius-backend
journalctl -u plasius-backend -n 50 --no-pager -f
cat /tmp/rescore.log
cat /tmp/backfill.log
```

---

## Tech Stack

- **Backend**: Python 3.14 + FastAPI + SQLAlchemy + APScheduler + SQLite
- **Frontend**: React + Vite + TypeScript + Tailwind CSS + TradingView Lightweight Charts
- **AI**: Google Gemini 2.5 Flash (`google-genai` SDK, NOT `google-generativeai` which is deprecated)
- **Price/Candles**: Finnhub (60 calls/min free)
- **Fundamentals**: yfinance (name, P/E, P/S, P/B, sector, industry, market cap)
- **Filings**: SEC EDGAR `data.sec.gov` (free, no auth, 10 req/s)
- **News + sentiment**: MarketAux (100 calls/day free)

---

## Environment Variables (`.env`)

```
DATABASE_URL=sqlite:///./plasius.db
FINNHUB_API_KEY=...
MARKETAUX_API_KEY=...
GEMINI_API_KEY=...
# FMP_API_KEY is present but mostly replaced by yfinance
```

---

## Scoring Algorithm (v2, as of 2026-05-14)

```
composite = 0.35 × trend_score
          + 0.25 × valuation_score
          + 0.25 × news_score
          + 0.15 × filing_score
```

**trend_score** = `0.50 × slope_score + 0.50 × cross_score`
- `slope_score`: SMA50 slope over 63 days, normalised `(slope + 0.002) / 0.007`
- `cross_score`: days since SMA50 crossed above SMA200
  - < 90 days → 1.0 (fresh, magnificent)
  - 90–252 days → 0.65 (confirmed)
  - 252–504 days → 0.30 (old)
  - > 504 days → 0.10 (very old — stock has been running for years)
  - no cross / below → 0.0
- Golden cross requires SMA20 > SMA50 > SMA200 (all three stacked)

**valuation_score**: P/E and P/S vs sector medians (yfinance data, updated daily)
- No P/E AND no P/S → score = 0.0, composite hard-capped at 0.54 (no Strong Buy without data)
- Overvalued (>2× sector P/E or >3× sector P/S) → composite capped at 0.45

**news_score**: average `sentiment_score` of last 3 MarketAux articles, normalised (-1..+1) → (0..1)
- No news → 0.5 neutral

**filing_score**: `revenue_trend` from most recent Gemini-summarised SEC filing
- accelerating → 0.90, stable → 0.60, decelerating → 0.30, declining → 0.10
- No summary → 0.5 neutral

**Score bands**: ≥0.75 Strong Buy | 0.55–0.74 Buy | 0.40–0.54 Watch | <0.40 Not Recommended

**Earnings bonus**: +0.05 if earnings within 14 days (capped at 1.0)

---

## Data Jobs Schedule (Budapest / Europe/Budapest time)

| Job | Schedule | API |
|-----|----------|-----|
| `refresh_universe` | Daily 6:00 AM | iShares ETF CSVs + Finnhub |
| `fetch_ohlcv` | Every 30 min, 9 AM–5:30 PM ET | Finnhub candles |
| `compute_scores` | Every 4h + after OHLCV | Local only (pandas, no API) |
| `fetch_fundamentals` | Daily 7:00 AM | yfinance |
| `fetch_news` | 4× daily | MarketAux |
| `fetch_earnings` | Daily 6:30 AM | Finnhub |
| `fetch_filings` | Daily 8:00 AM | SEC EDGAR |
| `run_ai_analysis` | Weekly Sunday 2:00 AM | Gemini 2.5 Flash |
| `evaluate_alerts` | Every 2 min (market hours) | DB reads only |

---

## Stock Universe (~1,400 tickers)

Sources:
1. Russell 2000 Growth (IWO ETF) — iShares CSV
2. Russell Midcap Growth (IWP ETF) — iShares CSV
3. Sector theme baskets (PAVE, XBI, ITA, SOXX filtered <$100B cap, WGMI)
4. Recent IPOs via Finnhub calendar (last 36 months, price > $5)
5. **User watchlist** — always included regardless of exclusion rules

Exclusions: market cap > $200B, or in Nasdaq 100 for 5+ years
Exception: watchlist stocks are never excluded.

---

## AI Analysis (Gemini 2.5 Flash)

Two prompts:
1. **Filing summary** (`summarize_filing`): returns `summary`, `key_risks`, `revenue_trend`, `guidance`, `investment_relevance`
2. **Bull/Bear** (`generate_bull_bear_analysis`): returns `bull_case`, `bear_case`, `thesis`, `key_catalysts`, `key_risks`, `time_horizon`, `confidence`

On-demand endpoint: `POST /api/analysis/{ticker}` — rate-limited to 1× per 24h per ticker server-side.
Weekly job runs automatically on the top 20 scored stocks.

SDK: `google-genai` (new). Client init: `genai.Client(api_key=...)`. Call: `client.models.generate_content(model="gemini-2.5-flash", contents=prompt)`. Do NOT use `google.generativeai` (deprecated, different API).

---

## Key Files

```
backend/
  main.py                   FastAPI app, lifespan, router registration, FOMC seeding
  config.py                 Pydantic Settings from .env
  database.py               SQLite engine, init_db(), _run_migrations() (additive ALTER TABLE)
  models/
    stock.py                Stock, PriceBar, SMASnapshot (golden_cross_days added in v2)
    fundamentals.py         FundamentalData, SectorMedian
    news.py                 NewsItem (sentiment_score, relevance_score from MarketAux)
    filings.py              SECFiling, FilingSummary (revenue_trend drives filing_score)
    events.py               EarningsEvent, FOMCEvent, AlertBanner
    scores.py               RecommendationScore
  services/
    indicators.py           compute_trend_score() — golden cross recency detection
    scoring.py              score_all() — 4-factor composite, batched 50 at a time (OOM prevention)
    gemini_client.py        summarize_filing(), generate_bull_bear_analysis()
    finnhub_client.py       get_quote, get_candles, get_company_profile, etc.
    rate_limiter.py         TokenBucket (Finnhub/EDGAR), DailyBudget (MarketAux)
  routers/
    recommendations.py      GET /api/recommendations — bulk lookup, 4 queries total
    events.py               GET /api/events?watchlist_only=true (default)
    status.py               GET /api/status — live stats (stocks, scored, bars, news, earnings)
    ai_analysis.py          POST /api/analysis/{ticker}
  scripts/
    backfill_profiles.py    One-time: fix name/industry/sector for all stocks via yfinance

frontend/src/
  types/index.ts            All TypeScript interfaces
  pages/
    Dashboard.tsx           Ranked list + watchlist section + stats strip + events sidebar
    StockDetail.tsx         Chart + tabs (News / SEC Filings / AI Analysis) + earnings banner
    About.tsx               How it works, times in Budapest timezone
  components/
    StockCard.tsx           Shows golden_cross_days as "✓ 45d" or "✓ 6mo"
    AIAnalysisPanel.tsx     Bull/Bear, always shows Rerun button (24h cooldown enforced server-side)
    EventCalendar.tsx       FOMC + earnings (watchlist-only by default)
    PriceChart.tsx          TradingView candlesticks + SMA50 (amber) + SMA200 (indigo)
```

---

## Known Limitations / Future Work

- **HTTPS**: Let's Encrypt won't issue certs for `*.amazonaws.com` hostnames. Need a custom domain.
- **Mobile**: Partially responsive, not fully audited on small screens.
- **Filing scores**: Most stocks won't have a Gemini summary yet — defaults to 0.5 neutral. Improves as the weekly job accumulates summaries.
- **News for low-coverage tickers**: MarketAux may return 0 articles for small-caps — defaults to 0.5 neutral.
- **OOM risk**: Score recompute batches 50 stocks at a time to stay within 1.8 GB RAM. Don't lower BATCH_SIZE or load relationships eagerly.

---

## Important Gotchas

- **Never use `google.generativeai`** — it's deprecated. Use `google-genai` package, `from google import genai`.
- **SQLite WAL mode** is set via pragma on every connection — required for concurrent reads while the scheduler writes.
- **Score recompute batching**: `score_all()` in `scoring.py` must remain batched. Loading all 500K+ price bars at once kills the process on t4g.small.
- **No git on EC2**: The EC2 instance was deployed via rsync, not git clone. Use rsync to deploy, not `git pull`.
- **DB migrations**: New columns go in `database.py → _run_migrations()` as `ALTER TABLE ... ADD COLUMN` wrapped in try/except (idempotent).
- **Sector vs industry**: `stock.sector` = broad yfinance sector (e.g. "Technology"). `stock.industry` = granular yfinance industry (e.g. "Semiconductors"). Finnhub's `finnhubIndustry` is too broad for the `industry` field — don't overwrite with it.
- **Market cap units**: Finnhub `marketCapitalization` is in **millions** — multiply by 1,000,000. yfinance `marketCap` is already in dollars.
