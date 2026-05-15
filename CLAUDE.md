# Plasius — Claude Code Session Guide

This is an active production project. Read this before making any changes.

---

## EC2 Connection

```bash
ssh -i ~/.ssh/your-key.pem ubuntu@your-server.example.com
```

- SSH key: `~/.ssh/your-key.pem`
- App dir on EC2: `/opt/plasius/`
- Service: `plasius-backend.service` (systemd, FastAPI + APScheduler)
- Frontend: nginx → `/opt/plasius/frontend/dist/`
- DB: SQLite at `/opt/plasius/plasius.db`
- Python env: `/opt/plasius/venv/`

**No git on EC2.** Deploy via rsync only — see Deploy section below.

---

## Local Codebase

```
/Users/plasius/Desktop/plasius/
├── backend/          Python FastAPI backend
├── frontend/         React + Vite + TypeScript frontend
├── .env              API keys (not committed)
├── HANDOFF.md        Deep technical reference
└── CLAUDE.md         This file
```

---

## Deploy Workflow

```bash
# 1. Deploy backend changes
rsync -az -e "ssh -i ~/.ssh/your-key.pem" \
  /Users/plasius/Desktop/plasius/backend/ \
  ubuntu@your-server.example.com:/opt/plasius/backend/

# 2. Restart backend
ssh -i ~/.ssh/your-key.pem ubuntu@your-server.example.com \
  "sudo systemctl restart plasius-backend && sleep 3 && systemctl is-active plasius-backend"

# 3. Deploy frontend (build first)
cd /Users/plasius/Desktop/plasius/frontend && npm run build
rsync -az --delete -e "ssh -i ~/.ssh/your-key.pem" \
  /Users/plasius/Desktop/plasius/frontend/dist/ \
  ubuntu@your-server.example.com:/opt/plasius/frontend/dist/
```

For single-file backend changes, rsync just that file and restart. Frontend changes always require `npm run build` first.

---

## Useful EC2 Commands

```bash
# Live backend logs
ssh -i ~/.ssh/your-key.pem ubuntu@ec2-... "sudo journalctl -u plasius-backend -f --no-pager"

# Last errors
ssh -i ~/.ssh/your-key.pem ubuntu@ec2-... "sudo journalctl -u plasius-backend -n 30 --no-pager | grep -i error"

# Test API
ssh -i ~/.ssh/your-key.pem ubuntu@ec2-... "curl -s http://localhost:8000/api/recommendations?limit=2 | python3 -m json.tool"

# Background job logs
ssh -i ~/.ssh/your-key.pem ubuntu@ec2-... "tail -f /tmp/batch_analysis.log"
ssh -i ~/.ssh/your-key.pem ubuntu@ec2-... "tail -f /tmp/rescore.log"

# Run a Python script in app context
ssh -i ~/.ssh/your-key.pem ubuntu@ec2-... "cd /opt/plasius && source venv/bin/activate && python3 /tmp/myscript.py"
```

---

## Tech Stack

- **Backend**: Python 3.14 + FastAPI + SQLAlchemy (SQLite) + APScheduler
- **Frontend**: React + Vite + TypeScript + Tailwind + TradingView Lightweight Charts
- **AI**: Google Gemini 2.5 Flash — SDK: `google-genai` (`from google import genai`) ← **NOT** `google.generativeai` (deprecated, different API)
- **Fundamentals**: yfinance (P/E, P/S, ROE, operating margin, etc.)
- **Filings**: SEC EDGAR — submissions at `data.sec.gov`, documents at `www.sec.gov/Archives` (important: different hostnames)
- **News**: MarketAux (100 calls/day free tier)
- **Prices**: Finnhub (60 calls/min free tier)

---

## API Keys (in EC2 `/opt/plasius/.env`)

| Key | Notes |
|-----|-------|
| `GEMINI_API_KEY` | Current: `YOUR_GEMINI_API_KEY` — gemini-2.5-flash, 25 RPD free |
| `FINNHUB_API_KEY` | Free tier, 60 RPM |
| `MARKETAUX_API_KEY` | Free tier, 100 RPD |

To update a key on EC2: `ssh ... "sed -i 's/GEMINI_API_KEY=.*/GEMINI_API_KEY=NEW_KEY/' /opt/plasius/.env"`
Then restart backend.

---

## Scoring Formula (v2 current)

```
composite = 0.35 × trend_score
          + 0.25 × valuation_score   (P/E + P/S vs sector medians)
          + 0.25 × news_score        (MarketAux sentiment, last 3 articles)
          + 0.15 × filing_score      (Gemini SEC revenue_trend)
```

**Hard caps**: no fundamentals → cap 0.64 | overvalued → cap 0.45 | earnings bonus +0.05

**Score bands**: ≥0.75 Strong Buy | 0.55–0.74 Buy | 0.40–0.54 Watch | <0.40 Not Recommended

**Planned v3** (not yet implemented): adds `quality_score` (ROE, op. margin, D/E) and `growth_score` (rev growth YoY, EPS growth). See `HANDOFF.md` for formula details.

---

## DB Schema Changes

New columns always go in `backend/database.py → _run_migrations()` as `ALTER TABLE ... ADD COLUMN` wrapped in try/except (idempotent — runs every startup, ignores "column already exists").

---

## Critical Gotchas

1. **Gemini SDK**: use `from google import genai; client = genai.Client(api_key=...)`. Call: `client.models.generate_content(model="gemini-2.5-flash", contents=prompt)`. Do NOT import `google.generativeai`.

2. **EDGAR hostnames**: 
   - Submissions/metadata: `https://data.sec.gov/submissions/CIK{cik}.json`
   - Document files: `https://www.sec.gov/Archives/edgar/data/{cik}/{acc_clean}/{filename}`
   - Document discovery: `https://efts.sec.gov/LATEST/search-index?q="{accession_number}"`

3. **Score recompute batching**: `score_all()` in `scoring.py` batches 50 stocks at a time. Never reduce BATCH_SIZE or load price bars eagerly — the EC2 has only 1.8 GB RAM.

4. **SQLite WAL**: Set via pragma on every connection. Required for concurrent reads (scheduler) + writes (API).

5. **Finnhub market cap**: returned in **millions** — multiply ×1,000,000. yfinance `marketCap` is already in dollars.

6. **Key risks storage**: stored as `json.dumps(list)` in DB. The `parseRisks()` function in `FilingSummary.tsx` handles both JSON and legacy Python `str(list)` format.

7. **Watchlist stocks bypass exclusions**: mega-caps (>$200B) and Nasdaq-100 stocks are excluded from the universe, BUT watchlist stocks are always included regardless.

8. **Universe coverage**: ~1,400 tickers from Russell 2000 Growth (IWO), Russell Midcap Growth (IWP), and sector ETFs (PAVE, XBI, ITA, WGMI). Mega-caps like GOOGL, AMZN, AVGO, ASML, MA are NOT in the universe by default — add them to the watchlist to track.

---

## Running One-off Jobs on EC2

```bash
# Re-score all stocks (takes ~2 min)
ssh -i ~/.ssh/your-key.pem ubuntu@ec2-... "nohup bash -c '
  cd /opt/plasius && source venv/bin/activate && python3 -c \"
import asyncio
from backend.jobs.compute_scores import compute_scores_job
asyncio.run(compute_scores_job())
print(\\\"Done\\\")
\" > /tmp/rescore.log 2>&1' &"

# Generate AI analysis for a specific ticker (bypasses rate limit)
# See /tmp/unit_gen.py on EC2 as a template — replace TICKER

# Trigger fundamentals fetch
ssh -i ~/.ssh/your-key.pem ubuntu@ec2-... "nohup bash -c '
  cd /opt/plasius && source venv/bin/activate && python3 -c \"
from backend.jobs.fetch_fundamentals import fetch_fundamentals_job
fetch_fundamentals_job()
\" > /tmp/fundamentals.log 2>&1' &"
```

---

## Frontend Dev (local)

```bash
cd /Users/plasius/Desktop/plasius/frontend
npm run dev    # starts at http://localhost:5173, proxies API to EC2
npm run build  # production build → dist/
```

The `vite.config.ts` proxy points to the EC2 API, so local dev hits the live backend.

---

## Full Technical Reference

See `HANDOFF.md` in this directory for deeper details on the scoring algorithm, data pipeline, stock universe rules, and architectural decisions.
