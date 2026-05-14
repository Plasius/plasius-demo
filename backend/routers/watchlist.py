import asyncio
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.stock import Stock
from backend.schemas.stock import StockSchema

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/watchlist", tags=["watchlist"])


class WatchlistAdd(BaseModel):
    ticker: str


@router.get("", response_model=list[StockSchema])
def get_watchlist(db: Session = Depends(get_db)):
    return db.query(Stock).filter_by(in_watchlist=True).all()


@router.post("", response_model=StockSchema)
async def add_to_watchlist(body: WatchlistAdd, db: Session = Depends(get_db)):
    ticker = body.ticker.upper().strip()
    stock = db.query(Stock).filter_by(ticker=ticker).first()
    if stock:
        stock.in_watchlist = True
        stock.last_updated = datetime.utcnow()
        db.commit()
        db.refresh(stock)
    else:
        from backend.services.finnhub_client import get_company_profile
        try:
            profile = await get_company_profile(ticker)
        except Exception:
            profile = {}
        stock = Stock(
            ticker=ticker,
            name=profile.get("name", ticker),
            sector=profile.get("finnhubIndustry", ""),
            industry=profile.get("finnhubIndustry", ""),
            market_cap=float(profile.get("marketCapitalization", 0) or 0),
            source="watchlist",
            in_watchlist=True,
        )
        db.add(stock)
        db.commit()
        db.refresh(stock)
        # Kick off immediate OHLCV fetch in background
        asyncio.create_task(_bootstrap_ticker(ticker))

    return stock


@router.delete("/{ticker}")
def remove_from_watchlist(ticker: str, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter_by(ticker=ticker.upper()).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    stock.in_watchlist = False
    db.commit()
    return {"ok": True}


async def _bootstrap_ticker(ticker: str) -> None:
    from backend.jobs.fetch_ohlcv import _fetch_stock_ohlcv
    from backend.jobs.fetch_fundamentals import fetch_fundamentals_job
    from backend.database import SessionLocal
    db = SessionLocal()
    try:
        await _fetch_stock_ohlcv(ticker, db)
    finally:
        db.close()
