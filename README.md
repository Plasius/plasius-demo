# Plasius — Emerging Stock Intelligence

A full-stack stock recommendation system focused on high-potential, less-discovered US companies. Screens ~300–400 stocks from Russell 2000 Growth, Russell Midcap Growth, and sector ETFs using:

- **Moving average trend** — SMA50 trending up over 3+ months + golden cross (SMA50 > SMA200)
- **Valuation filter** — P/E and P/S vs sector medians; caps overvalued stocks
- **Real-time news** with red alert banners for live earnings/FOMC events
- **SEC filing summaries** and **AI bull/bear analysis** via Gemini

---

## Setup

### 1. API Keys (all free tier)

| Service | URL | Notes |
|---------|-----|-------|
| Finnhub | https://finnhub.io | 60 calls/min, real-time quotes |
| Financial Modeling Prep | https://financialmodelingprep.com | 250 calls/day, P/E and P/S data |
| MarketAux | https://marketaux.com | 100 calls/day, news + sentiment |
| Google Gemini | https://aistudio.google.com | Free tier, 1M tokens/day |

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and fill in your keys
```

### 3. Install dependencies

```bash
# Python backend
pip install -r requirements.txt

# Frontend
cd frontend && npm install
```

### 4. Launch

```bash
./start.sh
```

- **Backend**: http://localhost:8000 (API docs at `/docs`)
- **Frontend**: http://localhost:5173

On first launch, Plasius bootstraps the universe (~300 tickers) and fetches 1 year of price history — this takes ~10–15 minutes. The dashboard will show stocks as they become scored.

---

## Architecture

```
backend/
├── main.py              FastAPI app entry point
├── services/            API clients, scoring, indicators, alerts
├── jobs/                Scheduled data refresh jobs
├── routers/             REST API endpoints + WebSocket
└── models/              SQLAlchemy ORM models (SQLite)

frontend/src/
├── pages/               Dashboard, StockDetail
├── components/          AlertBanner, PriceChart, StockCard, AIAnalysisPanel, ...
├── hooks/               useWebSocket (auto-reconnect)
└── store/               Zustand alert store
```

## Scoring

```
composite = 0.65 × trend + 0.35 × valuation

trend:
  50% golden cross (SMA50 > SMA200)
  50% SMA50 slope over 63 trading days

valuation:
  60% P/E vs 2× sector median
  40% P/S vs 2× sector median
  Overvalued (>2× sector) → score capped at 0.45
```

Bands: **≥75 Strong Buy** | **55–74 Buy** | **40–54 Watch** | **<40 Skip**

## Adding stocks

Use the ticker search box on the dashboard to add any US ticker to your watchlist. It will be fetched immediately and included regardless of exclusion rules (including mega-caps).

## Red Banner

Fires automatically when:
- An earnings report for a recommended stock is releasing **now** (BMO/AMC window)
- FOMC statement is expected **today** (1:45–3:30 PM ET)
- Breaking news with high relevance or negative sentiment hits a recommended stock

Banners are dismissible and auto-expire (4h for earnings/FOMC, 1h for news).
