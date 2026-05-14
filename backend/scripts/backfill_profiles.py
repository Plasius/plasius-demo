"""
One-time script: backfill name, sector, industry, market_cap for all stocks
using yfinance (most accurate), falling back to Finnhub profile.

Run: python -m backend.scripts.backfill_profiles
"""
import asyncio
import logging
import sys
from datetime import datetime

import yfinance as yf

from backend.database import SessionLocal
from backend.models.stock import Stock
from backend.services.finnhub_client import get_company_profile

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _yf_profile(ticker: str) -> dict:
    try:
        info = yf.Ticker(ticker).info
        return {
            "name": (info.get("longName") or info.get("shortName") or "").strip(),
            "sector": (info.get("sector") or "").strip(),
            "industry": (info.get("industry") or "").strip(),
            "market_cap": float(info.get("marketCap") or 0),
        }
    except Exception:
        return {}


async def backfill():
    db = SessionLocal()
    try:
        stocks = db.query(Stock).all()
    finally:
        db.close()

    # Priority: stocks with name == ticker or empty industry (worst quality)
    needs_fix = [s for s in stocks if s.name == s.ticker or not s.industry]
    rest = [s for s in stocks if s not in needs_fix]
    targets = needs_fix + rest

    logger.info(f"Processing {len(targets)} stocks ({len(needs_fix)} with missing data first)")

    fixed = 0
    for i, stock in enumerate(targets):
        try:
            # Try yfinance first
            data = await asyncio.get_event_loop().run_in_executor(None, _yf_profile, stock.ticker)

            if not data.get("name") and not data.get("sector"):
                # Fallback to Finnhub
                try:
                    profile = await get_company_profile(stock.ticker)
                    finn_name = (profile.get("name") or "").strip()
                    finn_industry = (profile.get("finnhubIndustry") or "").strip()
                    finn_cap = float(profile.get("marketCapitalization", 0) or 0) * 1_000_000
                    data = {
                        "name": finn_name,
                        "sector": finn_industry,
                        "industry": "",  # Finnhub industry is too broad for this field
                        "market_cap": finn_cap,
                    }
                except Exception:
                    pass

            if not data:
                continue

            db = SessionLocal()
            try:
                s = db.query(Stock).filter_by(ticker=stock.ticker).first()
                if s is None:
                    continue
                changed = False
                if data.get("name"):
                    s.name = data["name"]
                    changed = True
                if data.get("sector"):
                    s.sector = data["sector"]
                    changed = True
                if data.get("industry"):
                    s.industry = data["industry"]
                    changed = True
                if data.get("market_cap") and data["market_cap"] > 0:
                    s.market_cap = data["market_cap"]
                    changed = True
                if changed:
                    s.last_updated = datetime.utcnow()
                    db.commit()
                    fixed += 1
            finally:
                db.close()

        except Exception as e:
            logger.debug(f"{stock.ticker}: error — {e}")

        if (i + 1) % 10 == 0:
            logger.info(f"  {i+1}/{len(targets)} processed, {fixed} fixed so far")

        await asyncio.sleep(0.2)  # yfinance rate limit

    logger.info(f"Done: {fixed}/{len(targets)} stocks updated")


if __name__ == "__main__":
    asyncio.run(backfill())
