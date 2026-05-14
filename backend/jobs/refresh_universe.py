import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path

from backend.database import SessionLocal
from backend.models.stock import Stock
from backend.services.universe import (
    fetch_nasdaq100_tickers,
    fetch_russell2000_growth,
    fetch_russell_midcap_growth,
    merge_universe,
)
from backend.services.finnhub_client import get_company_profile

logger = logging.getLogger(__name__)
FALLBACK_PATH = Path(__file__).parent.parent / "data" / "fallback_universe.json"


async def refresh_universe_job() -> None:
    logger.info("refresh_universe: starting")
    nasdaq = await fetch_nasdaq100_tickers()
    russell2k = await fetch_russell2000_growth()
    russell_mid = await fetch_russell_midcap_growth()

    fallback: list[str] = []
    if FALLBACK_PATH.exists():
        fallback = json.loads(FALLBACK_PATH.read_text())

    db = SessionLocal()
    try:
        watchlist = [s.ticker for s in db.query(Stock).filter_by(in_watchlist=True).all()]
        tickers = merge_universe(nasdaq, russell2k, russell_mid, fallback, watchlist=watchlist)

        existing = {s.ticker for s in db.query(Stock).all()}
        new_tickers = [t for t in tickers if t not in existing]
        logger.info(f"refresh_universe: {len(tickers)} total, {len(new_tickers)} new")

        # Insert all new tickers immediately with placeholder data
        for ticker in new_tickers:
            db.add(Stock(
                ticker=ticker,
                name=ticker,
                sector="",
                industry="",
                market_cap=0.0,
                source="universe",
                last_updated=datetime.utcnow(),
            ))
        db.commit()
        logger.info(f"refresh_universe: inserted {len(new_tickers)} tickers")
    finally:
        db.close()

    # Fetch profiles in background, respecting rate limits
    asyncio.create_task(_backfill_profiles())


async def _backfill_profiles() -> None:
    """Fetch company profiles for stocks that still have empty names."""
    db = SessionLocal()
    try:
        stocks = db.query(Stock).filter(Stock.name == Stock.ticker).all()
        tickers = [s.ticker for s in stocks]
    finally:
        db.close()

    logger.info(f"refresh_universe: backfilling profiles for {len(tickers)} stocks")
    for ticker in tickers:
        try:
            profile = await get_company_profile(ticker)
            if not profile:
                continue
            db = SessionLocal()
            try:
                stock = db.query(Stock).filter_by(ticker=ticker).first()
                if stock:
                    finn_name = (profile.get("name") or "").strip()
                    if finn_name:
                        stock.name = finn_name
                    finn_industry = (profile.get("finnhubIndustry") or "").strip()
                    if finn_industry and not stock.sector:
                        stock.sector = finn_industry
                    # Don't overwrite industry with the broad Finnhub category —
                    # yfinance will fill a more granular value later
                    stock.market_cap = float(profile.get("marketCapitalization", 0) or 0) * 1_000_000
                    stock.last_updated = datetime.utcnow()
                    db.commit()
            finally:
                db.close()
        except Exception as e:
            logger.debug(f"refresh_universe: profile failed for {ticker}: {e}")
        await asyncio.sleep(0.05)  # gentle pacing — token bucket handles the real limiting

    logger.info("refresh_universe: profile backfill complete")
