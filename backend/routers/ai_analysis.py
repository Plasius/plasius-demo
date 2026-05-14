import asyncio
import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.stock import Stock
from backend.models.fundamentals import FundamentalData
from backend.models.news import NewsItem

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/analysis", tags=["analysis"])

_last_run: dict[str, datetime] = {}


class AnalysisResponse(BaseModel):
    ticker: str
    bull_case: str
    bear_case: str
    thesis: str
    key_catalysts: list[str]
    key_risks: list[str]
    time_horizon: str
    confidence: str
    generated_at: str


@router.post("/{ticker}", response_model=AnalysisResponse)
async def run_analysis(ticker: str, db: Session = Depends(get_db)):
    ticker = ticker.upper()
    last = _last_run.get(ticker)
    if last and datetime.utcnow() - last < timedelta(hours=24):
        raise HTTPException(status_code=429, detail="Analysis already run in last 24h. Try again later.")

    stock = db.query(Stock).filter_by(ticker=ticker).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")

    fund = db.query(FundamentalData).filter_by(ticker=ticker).first()
    recent_news = (
        db.query(NewsItem)
        .filter_by(ticker=ticker)
        .order_by(NewsItem.published_at.desc())
        .limit(8)
        .all()
    )
    headlines = [n.headline for n in recent_news]

    snap = stock.sma_snapshot
    if snap and snap.golden_cross and snap.is_trending_up:
        trend_desc = "Strong uptrend — SMA50 above SMA200 and rising"
    elif snap and snap.golden_cross:
        trend_desc = "Golden cross present, momentum moderating"
    elif snap and snap.is_trending_up:
        trend_desc = "Rising but below SMA200"
    else:
        trend_desc = "No strong trend"

    filing_summary = ""
    from backend.models.filings import SECFiling, FilingSummary
    filing = (
        db.query(SECFiling)
        .filter_by(ticker=ticker)
        .order_by(SECFiling.filed_date.desc())
        .first()
    )
    if filing:
        fs = db.query(FilingSummary).filter_by(accession_number=filing.accession_number).first()
        if fs:
            filing_summary = fs.summary

    from backend.services.gemini_client import generate_bull_bear_analysis
    result = await generate_bull_bear_analysis(
        ticker=ticker,
        company_name=stock.name,
        sector=stock.sector,
        recent_headlines=headlines,
        filing_summary=filing_summary,
        pe_ttm=fund.pe_ttm if fund else 0.0,
        ps_ttm=fund.ps_ttm if fund else 0.0,
        price_trend=trend_desc,
    )

    if not result:
        raise HTTPException(status_code=503, detail="AI analysis unavailable. Check Gemini API key.")

    _last_run[ticker] = datetime.utcnow()

    return AnalysisResponse(
        ticker=ticker,
        bull_case=result.get("bull_case", ""),
        bear_case=result.get("bear_case", ""),
        thesis=result.get("thesis", ""),
        key_catalysts=result.get("key_catalysts", []),
        key_risks=result.get("key_risks", []),
        time_horizon=result.get("time_horizon", "6 months"),
        confidence=result.get("confidence", "low"),
        generated_at=datetime.utcnow().isoformat(),
    )
