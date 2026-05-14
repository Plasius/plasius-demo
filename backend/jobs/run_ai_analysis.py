"""
Daily AI analysis job — runs Gemini bull/bear deep-dive on the top 50 scored stocks.

Budget: gemini-2.5-flash free tier = 250 requests/day.
This job uses at most 50 calls/run (1 per stock). Filing summaries use a separate
budget drawn from the same pool during fetch_filings — kept under 30/day.
Total daily Gemini usage: ~80/250 — well within free tier.

Results are upserted into the ai_analyses table and served via GET /api/analysis/{ticker}.
"""
import asyncio
import json
import logging
from datetime import datetime

from backend.database import SessionLocal
from backend.models.scores import RecommendationScore
from backend.models.stock import Stock
from backend.models.fundamentals import FundamentalData
from backend.models.filings import SECFiling, FilingSummary, AIAnalysis
from backend.models.news import NewsItem
from backend.services.gemini_client import generate_bull_bear_analysis
from backend.routers.ai_analysis import _build_trend_desc

logger = logging.getLogger(__name__)

DAILY_LIMIT = 50   # stocks per run — well within 250 RPD free quota


async def run_ai_analysis_job() -> None:
    logger.info("run_ai_analysis: starting (top %d stocks)", DAILY_LIMIT)
    db = SessionLocal()
    try:
        # Always include watchlist stocks first, then fill with top-scored
        from backend.models.stock import Stock as S
        watchlist_tickers = {
            s.ticker for s in db.query(S).filter_by(in_watchlist=True, excluded=False).all()
        }
        top_scores = (
            db.query(RecommendationScore)
            .filter(RecommendationScore.recommendation.in_(["strong_buy", "buy"]))
            .order_by(RecommendationScore.composite_score.desc())
            .limit(DAILY_LIMIT)
            .all()
        )
        # Watchlist first, then top scored (deduplicated)
        ranked = [r.ticker for r in top_scores]
        tickers = list(watchlist_tickers) + [t for t in ranked if t not in watchlist_tickers]
        tickers = tickers[:DAILY_LIMIT]
    finally:
        db.close()

    success = 0
    for ticker in tickers:
        try:
            saved = await _analyse_and_save(ticker)
            if saved:
                success += 1
            await asyncio.sleep(6)  # ~10 RPM safe — free tier allows 10 RPM
        except Exception as e:
            logger.error("run_ai_analysis: failed for %s: %s", ticker, e)

    logger.info("run_ai_analysis: done — %d/%d saved", success, len(tickers))


async def _analyse_and_save(ticker: str) -> bool:
    db = SessionLocal()
    try:
        stock = db.query(Stock).filter_by(ticker=ticker).first()
        if not stock:
            return False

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

        trend_desc = _build_trend_desc(stock)
    finally:
        db.close()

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
        logger.warning("run_ai_analysis: empty result for %s", ticker)
        return False

    db = SessionLocal()
    try:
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
        logger.info("run_ai_analysis: saved %s", ticker)
        return True
    finally:
        db.close()
