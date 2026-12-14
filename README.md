# Plasius: emerging-stock intelligence

**A self-hosted stock screener that pulls from six free data sources, scores ~1,400 US growth stocks every four hours, and alerts you live when earnings or Fed news land.** It looks for candidates before they become household names, so it deliberately leaves out mega-caps.

![Dashboard: scored recommendations and the macro calendar](docs/screenshots/plasius-dashboard.png)

| Stock detail: price, moving averages, valuation | How it works (built into the app) |
|---|---|
| ![Stock detail with candlestick chart and SMA50/SMA200](docs/screenshots/plasius-stock.png) | ![The in-app explainer page](docs/screenshots/plasius-about.png) |

*Screenshots are from a fresh local run on Yahoo Finance data only. With API keys, the news feed, filing summaries and the Gemini "AI deep dive" fill in too.*

## What it does

- **Builds its own universe**: Russell 2000 Growth and Russell Midcap Growth holdings plus sector ETFs, refreshed daily, with a curated fallback list when a scrape fails. Your watchlist is always included.
- **Scores every stock** with at least 200 daily bars: `0.35 × trend + 0.25 × valuation + 0.25 × news + 0.15 × filings`. Trend is the SMA50 slope plus how recent the golden cross was. Valuation is P/E and P/S against the sector median. News is the sentiment of recent articles, and filings is the revenue trend Gemini reads from SEC reports. Overvalued stocks are capped, and so are stocks with no fundamentals. The result is a Strong Buy, Buy or Watch rating.
- **News and filings**: Finnhub headlines scored with VADER sentiment, MarketAux news, and SEC EDGAR filings summarised.
- **AI analysis**: a daily Gemini bull/bear write-up for the top 50, saved to the database, with an on-demand re-run.
- **Live alerts over WebSocket**: a red banner when a recommended stock reports earnings, on FOMC statement day, or when high-impact negative news hits.
- **Stays inside free tiers**: a rate limiter per provider (55 calls/min Finnhub, 240/day FMP, 90/day MarketAux) and a log of every call.

## Quick start

Needs Python 3.11+ and Node.js 18+.

```bash
git clone https://github.com/Plasius/plasius-demo.git && cd plasius-demo
cp .env.example .env            # keys are optional; leave them empty to run on Yahoo data only
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
(cd frontend && npm install)
./start.sh
```

- Frontend: <http://localhost:5173>
- API and Swagger docs: <http://localhost:8000/docs>

On first start it bootstraps the universe and two years of daily prices (~10 minutes). Cards appear as stocks get scored. To fill in news, fundamentals and AI analysis, add free keys from [Finnhub](https://finnhub.io), [Financial Modeling Prep](https://financialmodelingprep.com), [MarketAux](https://marketaux.com) and [Google AI Studio](https://aistudio.google.com) to `.env`.

## Architecture

```mermaid
flowchart LR
  subgraph Sources["Free data sources"]
    Y[Yahoo Finance<br/>prices, fundamentals]
    F[Finnhub<br/>profiles, news, earnings]
    M[FMP<br/>P/E, P/S]
    MX[MarketAux<br/>news sentiment]
    E[SEC EDGAR<br/>filings]
    G[Gemini<br/>analysis]
  end
  subgraph Backend["FastAPI backend"]
    S[APScheduler jobs<br/>universe · prices · fundamentals<br/>scores · news · filings · AI · alerts]
    RL[Per-provider rate limiters]
    DB[(SQLite<br/>SQLAlchemy)]
    API[REST + WebSocket]
    S --> RL --> Sources
    S --> DB --> API
  end
  API --> UI[React + Vite<br/>Tailwind · lightweight-charts · Zustand]
```

| Job | When |
|---|---|
| Refresh universe | daily 06:00 |
| Earnings calendar | daily 06:30 |
| Fundamentals | daily 07:00 |
| SEC filings | daily 08:00 |
| AI analysis (top 50) | daily 09:30 |
| Prices | every 30 min |
| Scores | every 4 h |
| News | every 6 h |
| Alert evaluation | every 2 min |

```
backend/
├── main.py         FastAPI app, startup bootstrap
├── scheduler.py    job schedule
├── jobs/           one file per scheduled job
├── services/       API clients, rate limiter, indicators, scoring, alert engine
├── routers/        REST endpoints + WebSocket
└── models/         SQLAlchemy models
frontend/src/
├── pages/          Dashboard, StockDetail, About
└── components/     StockCard, PriceChart, NewsFeed, FilingSummary, AIAnalysisPanel, AlertBanner, EventCalendar
```

## How I built it

I built it with **Claude Code** in May 2026, from an empty folder to a deployed app on a small cloud server. The git history shows the loop: get a feature working, look at the real data, fix what the data shows. For example, company names were missing until the profile backfill was added, the EDGAR lookup used the wrong host, and the scores bunched up until scoring v2 added golden-cross recency. Most of the engineering went into making six free APIs with different limits behave as one reliable pipeline. [`HANDOFF.md`](HANDOFF.md) is the project state I kept for picking the work up in a new session.

*Not investment advice: a personal research tool.*
