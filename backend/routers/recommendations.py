from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.scores import RecommendationScore
from backend.models.stock import Stock, SMASnapshot
from backend.models.fundamentals import FundamentalData
from backend.models.events import EarningsEvent
from backend.schemas.recommendation import RecommendationSchema

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


def _bulk_lookup(tickers: list[str], db: Session) -> tuple[dict, dict, dict, dict]:
    """Single-pass bulk fetch of Stock, SMASnapshot, FundamentalData, upcoming EarningsEvent."""
    stocks = {s.ticker: s for s in db.query(Stock).filter(Stock.ticker.in_(tickers)).all()}
    snaps  = {s.ticker: s for s in db.query(SMASnapshot).filter(SMASnapshot.ticker.in_(tickers)).all()}
    funds  = {f.ticker: f for f in db.query(FundamentalData).filter(FundamentalData.ticker.in_(tickers)).all()}
    earnings = {
        e.ticker: e for e in db.query(EarningsEvent).filter(
            EarningsEvent.ticker.in_(tickers),
            EarningsEvent.report_date >= date.today(),
            EarningsEvent.report_date <= date.today() + timedelta(days=30),
        ).all()
    }
    return stocks, snaps, funds, earnings


def _build_result(
    score,
    stocks: dict,
    snaps: dict,
    funds: dict,
    earnings: dict,
) -> RecommendationSchema | None:
    stock = stocks.get(score.ticker)
    if not stock:
        return None
    snap = snaps.get(score.ticker)
    fund = funds.get(score.ticker)
    ev   = earnings.get(score.ticker)
    return RecommendationSchema(
        ticker=score.ticker,
        name=stock.name,
        sector=stock.sector,
        industry=stock.industry,
        in_watchlist=stock.in_watchlist,
        current_price=getattr(score, "current_price", 0.0),
        composite_score=score.composite_score,
        trend_score=score.trend_score,
        valuation_score=score.valuation_score,
        news_score=getattr(score, "news_score", 0.5),
        filing_score=getattr(score, "filing_score", 0.5),
        recommendation=score.recommendation,
        is_overvalued=score.is_overvalued,
        has_upcoming_earnings=score.has_upcoming_earnings,
        earnings_date=ev.report_date if ev else None,
        earnings_time=ev.release_time if ev else None,
        pe_ttm=fund.pe_ttm if fund else 0.0,
        ps_ttm=fund.ps_ttm if fund else 0.0,
        eps_ttm=getattr(fund, "eps_ttm", 0.0) if fund else 0.0,
        market_cap=stock.market_cap if stock else 0.0,
        sma50=snap.sma50_current if snap else 0.0,
        sma200=snap.sma200_current if snap else 0.0,
        golden_cross=snap.golden_cross if snap else False,
        golden_cross_days=snap.golden_cross_days if snap else -1,
        is_trending_up=snap.is_trending_up if snap else False,
        computed_at=score.computed_at,
    )


@router.get("/{ticker}", response_model=RecommendationSchema)
def get_recommendation(ticker: str, db: Session = Depends(get_db)):
    from fastapi import HTTPException
    score = db.query(RecommendationScore).filter_by(ticker=ticker.upper()).first()
    if not score:
        raise HTTPException(status_code=404, detail="No score for ticker")
    stocks, snaps, funds, earnings = _bulk_lookup([score.ticker], db)
    result = _build_result(score, stocks, snaps, funds, earnings)
    if not result:
        raise HTTPException(status_code=404, detail="Stock data missing")
    return result


@router.get("", response_model=list[RecommendationSchema])
def get_recommendations(
    limit: int = Query(default=30, le=100),
    min_score: float = Query(default=0.0),
    recommendation: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    watchlist_tickers = {
        s.ticker for s in db.query(Stock).filter_by(in_watchlist=True, excluded=False).all()
    }

    if recommendation:
        # Tier filter: single flat query — watchlist stocks only appear if they
        # genuinely have that recommendation, no special pinning
        all_scores = (
            db.query(RecommendationScore)
            .filter(
                RecommendationScore.composite_score >= min_score,
                RecommendationScore.recommendation == recommendation,
            )
            .order_by(RecommendationScore.composite_score.desc())
            .limit(limit)
            .all()
        )
    else:
        # "All" tab: watchlist pinned at top regardless of score, then ranked rest
        watchlist_scores = (
            db.query(RecommendationScore)
            .filter(RecommendationScore.ticker.in_(watchlist_tickers))
            .order_by(RecommendationScore.composite_score.desc())
            .all()
        ) if watchlist_tickers else []

        regular_scores = (
            db.query(RecommendationScore)
            .filter(
                RecommendationScore.composite_score >= min_score,
                RecommendationScore.ticker.notin_(watchlist_tickers),
            )
            .order_by(RecommendationScore.composite_score.desc())
            .limit(limit)
            .all()
        )
        all_scores = list(watchlist_scores) + list(regular_scores)
    all_tickers = [s.ticker for s in all_scores]
    stocks, snaps, funds, earnings = _bulk_lookup(all_tickers, db)

    results = []
    seen = set()
    for score in all_scores:
        if score.ticker in seen:
            continue
        seen.add(score.ticker)
        item = _build_result(score, stocks, snaps, funds, earnings)
        if item:
            results.append(item)

    return results[:limit + (len(watchlist_scores) if not recommendation else 0)]
