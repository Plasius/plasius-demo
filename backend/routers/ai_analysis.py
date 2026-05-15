import json
import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.stock import Stock
from backend.models.fundamentals import FundamentalData
from backend.models.news import NewsItem
from backend.models.filings import SECFiling, FilingSummary, AIAnalysis

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/analysis", tags=["analysis"])

# In-memory cooldown guard (per process — resets on restart, DB is the real guard)
_last_run: dict[str, datetime] = {}

COOLDOWN_HOURS = 24  # minimum hours between on-demand runs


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


def _row_to_response(row: AIAnalysis) -> AnalysisResponse:
    try:
        catalysts = json.loads(row.key_catalysts) if row.key_catalysts else []
    except Exception:
        catalysts = [row.key_catalysts] if row.key_catalysts else []
    try:
        risks = json.loads(row.key_risks) if row.key_risks else []
    except Exception:
        risks = [row.key_risks] if row.key_risks else []
    return AnalysisResponse(
        ticker=row.ticker,
        bull_case=row.bull_case,
        bear_case=row.bear_case,
        thesis=row.thesis,
        key_catalysts=catalysts,
        key_risks=risks,
        time_horizon=row.time_horizon,
        confidence=row.confidence,
        generated_at=row.generated_at.isoformat(),
    )


def _build_trend_desc(stock: Stock) -> str:
    snap = stock.sma_snapshot if stock else None
    if not snap or snap.sma50_current == 0:
        return "Insufficient price data"
    days = snap.golden_cross_days if hasattr(snap, "golden_cross_days") else -1
    if snap.golden_cross and snap.is_trending_up:
        age = f" ({days}d ago)" if days >= 0 else ""
        return f"Strong uptrend — golden cross{age}, SMA50 rising above SMA200"
    if snap.golden_cross:
        return "Golden cross present but momentum moderating"
    if snap.is_trending_up:
        return "Rising trend but SMA50 still below SMA200"
    return "No strong trend — sideways or declining"


@router.get("/{ticker}", response_model=AnalysisResponse)
def get_analysis(ticker: str, db: Session = Depends(get_db)):
    """Return the most recent persisted analysis for a ticker, if any."""
    ticker = ticker.upper()
    row = db.query(AIAnalysis).filter_by(ticker=ticker).first()
    if not row:
        raise HTTPException(status_code=404, detail="No analysis yet — click Run Analysis")
    return _row_to_response(row)


@router.post("/{ticker}", response_model=AnalysisResponse)
async def run_analysis(ticker: str, db: Session = Depends(get_db)):
    """Generate a fresh Gemini bull/bear deep-dive and persist it."""
    ticker = ticker.upper()

    # Rate limit: check in-memory cache first (fast), then DB (accurate across restarts)
    last_mem = _last_run.get(ticker)
    if last_mem and datetime.utcnow() - last_mem < timedelta(hours=COOLDOWN_HOURS):
        remaining = COOLDOWN_HOURS - int((datetime.utcnow() - last_mem).total_seconds() / 3600)
        raise HTTPException(
            status_code=429,
            detail=f"Analysis rate-limited. Available again in ~{remaining}h."
        )
    existing = db.query(AIAnalysis).filter_by(ticker=ticker).first()
    if existing and datetime.utcnow() - existing.generated_at < timedelta(hours=COOLDOWN_HOURS):
        remaining = COOLDOWN_HOURS - int((datetime.utcnow() - existing.generated_at).total_seconds() / 3600)
        raise HTTPException(
            status_code=429,
            detail=f"Analysis already run recently. Available again in ~{remaining}h."
        )

    stock = db.query(Stock).filter_by(ticker=ticker).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")

    fund = db.query(FundamentalData).filter_by(ticker=ticker).first()
    headlines = [
        n.headline for n in
        db.query(NewsItem)
        .filter_by(ticker=ticker)
        .order_by(NewsItem.published_at.desc())
        .limit(8)
        .all()
    ]

    filing_summary = ""
    # Try the most recent filings until we can extract text (very new filings may not be indexed yet)
    recent_filings = (
        db.query(SECFiling)
        .filter_by(ticker=ticker)
        .order_by(SECFiling.filed_date.desc())
        .limit(4)
        .all()
    )
    from backend.services.edgar_client import get_company_cik, get_filing_document_text
    from backend.services.gemini_client import summarize_filing
    for filing in recent_filings:
        # If we already have a summary for this accession, use it
        fs = db.query(FilingSummary).filter_by(accession_number=filing.accession_number).first()
        if fs and fs.summary:
            filing_summary = fs.summary
            break
        # Try to fetch document text from EDGAR
        try:
            cik = await get_company_cik(ticker)
            if not cik:
                continue
            text = await get_filing_document_text(filing.accession_number, cik)
            if not text:
                logger.info("ai_analysis: no text for %s acc=%s, trying older filing", ticker, filing.accession_number)
                continue
            from backend.services.gemini_client import MODEL_PREMIUM
            summary_result = await summarize_filing(text, ticker, filing.form_type, model=MODEL_PREMIUM)
            if summary_result:
                new_fs = FilingSummary(
                    accession_number=filing.accession_number,
                    ticker=ticker,
                    form_type=filing.form_type,
                    summary=summary_result.get("summary", ""),
                    key_risks=json.dumps(summary_result.get("key_risks", [])),
                    revenue_trend=summary_result.get("revenue_trend", ""),
                    guidance=summary_result.get("guidance", ""),
                    investment_relevance=summary_result.get("investment_relevance", ""),
                )
                db.add(new_fs)
                db.commit()
                filing_summary = new_fs.summary
            break
        except Exception as e:
            logger.warning("Could not generate filing summary for %s acc=%s: %s", ticker, filing.accession_number, e)
            continue

    trend_desc = _build_trend_desc(stock)

    from backend.services.gemini_client import generate_bull_bear_analysis, MODEL_PREMIUM
    result = await generate_bull_bear_analysis(
        ticker=ticker,
        company_name=stock.name,
        sector=stock.sector,
        recent_headlines=headlines,
        filing_summary=filing_summary,
        pe_ttm=fund.pe_ttm if fund else 0.0,
        ps_ttm=fund.ps_ttm if fund else 0.0,
        price_trend=trend_desc,
        model=MODEL_PREMIUM,  # use best model for on-demand requests
    )

    if not result:
        raise HTTPException(status_code=503, detail="Gemini unavailable — check API key in server .env")

    # Persist / upsert
    row = db.query(AIAnalysis).filter_by(ticker=ticker).first()
    if row is None:
        row = AIAnalysis(ticker=ticker)
        db.add(row)
    row.bull_case     = result.get("bull_case", "")
    row.bear_case     = result.get("bear_case", "")
    row.thesis        = result.get("thesis", "")
    row.key_catalysts = json.dumps(result.get("key_catalysts", []))
    row.key_risks     = json.dumps(result.get("key_risks", []))
    row.time_horizon  = result.get("time_horizon", "6 months")
    row.confidence    = result.get("confidence", "low")
    row.generated_at  = datetime.utcnow()
    db.commit()

    _last_run[ticker] = datetime.utcnow()
    logger.info("ai_analysis: saved analysis for %s", ticker)
    return _row_to_response(row)
