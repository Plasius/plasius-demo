import asyncio
import logging

from backend.database import SessionLocal
from backend.models.scores import RecommendationScore
from backend.models.stock import Stock
from backend.models.fundamentals import FundamentalData
from backend.models.filings import SECFiling, FilingSummary
from backend.models.news import NewsItem
from backend.models.scores import RecommendationScore
from backend.services.gemini_client import summarize_filing, generate_bull_bear_analysis
from backend.services.edgar_client import get_filing_document_text

logger = logging.getLogger(__name__)


async def run_ai_analysis_job() -> None:
    logger.info("run_ai_analysis: starting")
    db = SessionLocal()
    try:
        top_scores = (
            db.query(RecommendationScore)
            .filter(RecommendationScore.recommendation.in_(["strong_buy", "buy"]))
            .order_by(RecommendationScore.composite_score.desc())
            .limit(20)
            .all()
        )
        tickers = [r.ticker for r in top_scores]
    finally:
        db.close()

    for ticker in tickers:
        try:
            await _analyse_one(ticker)
            await asyncio.sleep(5)
        except Exception as e:
            logger.error(f"run_ai_analysis: failed for {ticker}: {e}")

    logger.info("run_ai_analysis: done")


async def _analyse_one(ticker: str) -> None:
    db = SessionLocal()
    try:
        stock = db.query(Stock).filter_by(ticker=ticker).first()
        fund = db.query(FundamentalData).filter_by(ticker=ticker).first()
        filing = (
            db.query(SECFiling)
            .filter_by(ticker=ticker)
            .order_by(SECFiling.filed_date.desc())
            .first()
        )
        recent_news = (
            db.query(NewsItem)
            .filter_by(ticker=ticker)
            .order_by(NewsItem.published_at.desc())
            .limit(8)
            .all()
        )
        headlines = [n.headline for n in recent_news]

        snap = stock.sma_snapshot if stock else None
        if snap and snap.sma50_current > 0:
            if snap.golden_cross and snap.is_trending_up:
                trend_desc = "Strong uptrend — SMA50 above SMA200 and rising"
            elif snap.golden_cross:
                trend_desc = "Golden cross present but momentum slowing"
            elif snap.is_trending_up:
                trend_desc = "Rising but SMA50 below SMA200"
            else:
                trend_desc = "Downtrend or sideways"
        else:
            trend_desc = "Insufficient data"

        filing_summary_text = ""
        if filing:
            existing_summary = db.query(FilingSummary).filter_by(accession_number=filing.accession_number).first()
            if existing_summary:
                filing_summary_text = existing_summary.summary
            else:
                cik_map_result = None
                from backend.services.edgar_client import get_company_cik
                cik = await get_company_cik(ticker)
                if cik:
                    text = await get_filing_document_text(filing.accession_number, cik)
                    if text:
                        result = await summarize_filing(text, ticker, filing.form_type)
                        if result:
                            db.add(FilingSummary(
                                accession_number=filing.accession_number,
                                ticker=ticker,
                                form_type=filing.form_type,
                                summary=result.get("summary", ""),
                                key_risks=str(result.get("key_risks", [])),
                                revenue_trend=result.get("revenue_trend", ""),
                                guidance=result.get("guidance", ""),
                                investment_relevance=result.get("investment_relevance", ""),
                            ))
                            db.commit()
                            filing_summary_text = result.get("summary", "")
    finally:
        db.close()

    if not stock:
        return

    analysis = await generate_bull_bear_analysis(
        ticker=ticker,
        company_name=stock.name,
        sector=stock.sector,
        recent_headlines=headlines,
        filing_summary=filing_summary_text,
        pe_ttm=fund.pe_ttm if fund else 0.0,
        ps_ttm=fund.ps_ttm if fund else 0.0,
        price_trend=trend_desc,
    )

    if analysis:
        from backend.models.filings import FilingSummary as FS
        from datetime import datetime
        db = SessionLocal()
        try:
            from backend.models.filings import FilingSummary
            logger.info(f"run_ai_analysis: completed analysis for {ticker}")
        finally:
            db.close()
