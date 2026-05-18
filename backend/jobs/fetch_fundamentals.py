import asyncio
import logging
from collections import defaultdict
from datetime import date, datetime
from statistics import median

import yfinance as yf

from backend.database import SessionLocal
from backend.models.stock import Stock
from backend.models.fundamentals import FundamentalData, SectorMedian

logger = logging.getLogger(__name__)


def _fetch_yf_info(ticker: str) -> dict:
    """Synchronous yfinance info fetch — run in thread."""
    try:
        info = yf.Ticker(ticker).info
        long_name = (info.get("longName") or info.get("shortName") or "").strip()
        return {
            "pe_ttm": float(info.get("trailingPE") or 0),
            "ps_ttm": float(info.get("priceToSalesTrailing12Months") or 0),
            "pb_ttm": float(info.get("priceToBook") or 0),
            "gross_margin": float(info.get("grossMargins") or 0),
            "eps_ttm": float(info.get("trailingEps") or 0),
            "sector": info.get("sector") or "",
            "industry": info.get("industry") or "",
            "name": long_name,
            "market_cap": float(info.get("marketCap") or 0),
        }
    except Exception:
        return {}


def _update_sector_medians(db) -> None:
    """Recompute sector P/E and P/S medians from all FundamentalData rows."""
    rows = db.query(FundamentalData).all()
    pe_by_sector: dict[str, list[float]] = defaultdict(list)
    ps_by_sector: dict[str, list[float]] = defaultdict(list)

    for row in rows:
        stock = db.query(Stock).filter_by(ticker=row.ticker).first()
        sector = stock.sector if stock else ""
        if not sector:
            continue
        if row.pe_ttm and row.pe_ttm > 0:
            pe_by_sector[sector].append(row.pe_ttm)
        if row.ps_ttm and row.ps_ttm > 0:
            ps_by_sector[sector].append(row.ps_ttm)

    for sector in set(list(pe_by_sector.keys()) + list(ps_by_sector.keys())):
        sm = db.query(SectorMedian).filter_by(sector=sector).first()
        if sm is None:
            sm = SectorMedian(sector=sector)
            db.add(sm)
        if pe_by_sector[sector]:
            sm.median_pe = round(median(pe_by_sector[sector]), 2)
        if ps_by_sector[sector]:
            sm.median_ps = round(median(ps_by_sector[sector]), 2)
        sm.updated_at = datetime.utcnow()

    db.commit()
    logger.info(f"fetch_fundamentals: sector medians updated for {len(pe_by_sector)} sectors")


async def fetch_fundamentals_job() -> None:
    logger.info("fetch_fundamentals: starting")
    db = SessionLocal()
    try:
        all_stocks = db.query(Stock).filter_by(excluded=False).all()
    finally:
        db.close()

    priority = [s for s in all_stocks if s.in_watchlist]
    rest = [s for s in all_stocks if not s.in_watchlist]

    day_parity = date.today().day % 2
    rotation_half = rest[::2] if day_parity == 0 else rest[1::2]
    targets = priority + rotation_half

    logger.info(f"fetch_fundamentals: fetching {len(targets)} stocks via yfinance")

    loop = asyncio.get_event_loop()
    updated = 0

    for stock in targets:
        try:
            info = await loop.run_in_executor(None, _fetch_yf_info, stock.ticker)
            if not info or (info["pe_ttm"] == 0 and info["ps_ttm"] == 0):
                continue

            db = SessionLocal()
            try:
                stock_row = db.query(Stock).filter_by(ticker=stock.ticker).first()
                if stock_row is None:
                    continue

                fund = db.query(FundamentalData).filter_by(ticker=stock.ticker).first()
                if fund is None:
                    fund = FundamentalData(ticker=stock.ticker)
                    db.add(fund)
                fund.pe_ttm = info["pe_ttm"]
                fund.ps_ttm = info["ps_ttm"]
                fund.pb_ttm = info["pb_ttm"]
                fund.gross_margin = info["gross_margin"]
                fund.eps_ttm = info["eps_ttm"]
                fund.updated_at = datetime.utcnow()

                # Always update profile metadata from yfinance (more accurate than Finnhub)
                if info.get("name"):
                    stock_row.name = info["name"]
                if info.get("sector"):
                    stock_row.sector = info["sector"]
                if info.get("industry"):
                    stock_row.industry = info["industry"]
                if info.get("market_cap") and info["market_cap"] > 0:
                    stock_row.market_cap = info["market_cap"]

                db.commit()
                updated += 1
            finally:
                db.close()
        except Exception as e:
            logger.debug(f"fetch_fundamentals: failed for {stock.ticker}: {e}")

        await asyncio.sleep(0.15)

    # Recompute sector medians from accumulated data
    db = SessionLocal()
    try:
        _update_sector_medians(db)
    finally:
        db.close()

    logger.info(f"fetch_fundamentals: done — {updated}/{len(targets)} updated")
