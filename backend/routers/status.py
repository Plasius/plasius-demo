from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.database import get_db
from backend.models.stock import Stock, PriceBar, SMASnapshot
from backend.models.fundamentals import FundamentalData
from backend.models.scores import RecommendationScore
from backend.models.news import NewsItem
from backend.models.events import EarningsEvent

router = APIRouter(prefix="/status", tags=["status"])


@router.get("")
def get_status(db: Session = Depends(get_db)):
    stock_count = db.query(func.count(Stock.ticker)).scalar() or 0
    bar_count = db.query(func.count(PriceBar.id)).scalar() or 0
    scored_count = db.query(func.count(RecommendationScore.ticker)).scalar() or 0
    news_count = db.query(func.count(NewsItem.id)).scalar() or 0
    earnings_count = db.query(func.count(EarningsEvent.id)).scalar() or 0

    last_score = (
        db.query(func.max(RecommendationScore.computed_at)).scalar()
    )
    last_bar = (
        db.query(func.max(PriceBar.bar_date)).scalar()
    )
    last_fund = (
        db.query(func.max(FundamentalData.updated_at)).scalar()
    )
    last_news = (
        db.query(func.max(NewsItem.published_at)).scalar()
    )

    return {
        "stocks": stock_count,
        "price_bars": bar_count,
        "scored": scored_count,
        "news_items": news_count,
        "earnings_events": earnings_count,
        "last_scored_at": last_score.isoformat() if last_score else None,
        "last_price_bar": last_bar.isoformat() if last_bar else None,
        "last_fundamentals_at": last_fund.isoformat() if last_fund else None,
        "last_news_at": last_news.isoformat() if last_news else None,
    }
