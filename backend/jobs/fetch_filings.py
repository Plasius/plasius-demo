import asyncio
import logging
from datetime import datetime, date

from backend.database import SessionLocal
from backend.models.stock import Stock
from backend.models.filings import SECFiling
from backend.services.edgar_client import get_company_cik, get_recent_filings, load_cik_lookup

logger = logging.getLogger(__name__)


async def fetch_filings_job() -> None:
    logger.info("fetch_filings: starting")
    await load_cik_lookup()

    db = SessionLocal()
    try:
        tickers = [s.ticker for s in db.query(Stock).filter_by(excluded=False).all()]
    finally:
        db.close()

    added = 0
    for ticker in tickers:
        try:
            cik = await get_company_cik(ticker)
            if not cik:
                continue
            filings = await get_recent_filings(cik)
            db = SessionLocal()
            try:
                for f in filings:
                    acc = f["accession_number"]
                    if db.query(SECFiling).filter_by(accession_number=acc).first():
                        continue
                    try:
                        filed = date.fromisoformat(f["filed_date"])
                    except Exception:
                        filed = date.today()
                    db.add(SECFiling(
                        ticker=ticker,
                        accession_number=acc,
                        form_type=f["form_type"],
                        filed_date=filed,
                        period_of_report=f.get("period_of_report", ""),
                    ))
                    added += 1
                db.commit()
            finally:
                db.close()
        except Exception as e:
            logger.debug(f"fetch_filings: failed for {ticker}: {e}")
        await asyncio.sleep(0.2)

    logger.info(f"fetch_filings: done, {added} new filings indexed")
