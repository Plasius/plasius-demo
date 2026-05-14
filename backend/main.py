import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.database import init_db
from backend.scheduler import scheduler, register_jobs
from backend.services.rate_limiter import init_limiters, ensure_call_log_table
from backend.services.gemini_client import configure as configure_gemini
from backend.websocket_manager import manager

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    from backend.database import engine
    ensure_call_log_table(engine)
    init_db()
    init_limiters()
    configure_gemini()
    register_jobs()
    scheduler.start()
    logger.info("Plasius backend started")

    # Bootstrap universe and prices if DB is empty
    from backend.database import SessionLocal
    from backend.models.stock import Stock
    db = SessionLocal()
    stock_count = db.query(Stock).count()
    db.close()

    from backend.jobs.refresh_universe import refresh_universe_job
    from backend.jobs.fetch_earnings import fetch_earnings_job
    from backend.jobs.fetch_ohlcv import fetch_ohlcv_job
    from backend.jobs.fetch_fundamentals import fetch_fundamentals_job
    from backend.jobs.compute_scores import compute_scores_job
    from backend.jobs.seed_fomc import seed_fomc_dates
    from backend.jobs.seed_macro_events import seed_macro_events
    import asyncio

    seed_fomc_dates()    # idempotent — only inserts missing rows
    seed_macro_events()  # idempotent — CPI, NFP, PCE, PPI, GDP, FOMC Minutes

    async def _startup_pipeline():
        if stock_count == 0:
            logger.info("Empty DB — bootstrapping universe")
            await refresh_universe_job()
        await fetch_earnings_job()
        await fetch_ohlcv_job()
        await fetch_fundamentals_job()

    asyncio.create_task(_startup_pipeline())

    yield
    scheduler.shutdown()
    logger.info("Plasius backend stopped")


app = FastAPI(title="Plasius", description="Emerging Stock Intelligence", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from backend.routers import recommendations, stocks, news, alerts, watchlist, filings, events, ai_analysis, ws, status

app.include_router(recommendations.router, prefix="/api")
app.include_router(stocks.router, prefix="/api")
app.include_router(news.router, prefix="/api")
app.include_router(alerts.router, prefix="/api")
app.include_router(watchlist.router, prefix="/api")
app.include_router(filings.router, prefix="/api")
app.include_router(events.router, prefix="/api")
app.include_router(ai_analysis.router, prefix="/api")
app.include_router(status.router, prefix="/api")
app.include_router(ws.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Plasius"}
