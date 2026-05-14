import logging
from datetime import date, timedelta

from backend.database import SessionLocal
from backend.models.stock import Stock
from backend.models.events import EarningsEvent
from backend.services.finnhub_client import get_earnings_calendar

logger = logging.getLogger(__name__)


async def fetch_earnings_job() -> None:
    logger.info("fetch_earnings: starting")
    db = SessionLocal()
    try:
        known_tickers = {s.ticker for s in db.query(Stock).filter_by(excluded=False).all()}
    finally:
        db.close()

    from_date = date.today().isoformat()
    to_date = (date.today() + timedelta(days=60)).isoformat()

    try:
        events = await get_earnings_calendar(from_date, to_date)
    except Exception as e:
        logger.error(f"fetch_earnings: API call failed: {e}")
        return

    db = SessionLocal()
    try:
        for ev in events:
            ticker = ev.get("symbol", "").upper()
            if ticker not in known_tickers:
                continue
            report_date_str = ev.get("date", "")
            try:
                report_date = date.fromisoformat(report_date_str)
            except Exception:
                continue
            existing = db.query(EarningsEvent).filter_by(ticker=ticker, report_date=report_date).first()
            if existing:
                continue
            db.add(EarningsEvent(
                ticker=ticker,
                report_date=report_date,
                release_time=ev.get("hour", "TNS").upper()[:3],
                estimate_eps=float(ev.get("epsEstimate") or 0),
            ))
        db.commit()
        logger.info("fetch_earnings: done")
    finally:
        db.close()
