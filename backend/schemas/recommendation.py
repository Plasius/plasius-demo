from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel


class RecommendationSchema(BaseModel):
    ticker: str
    name: str
    sector: str
    industry: str
    in_watchlist: bool
    current_price: float
    composite_score: float
    trend_score: float
    valuation_score: float
    news_score: float
    filing_score: float
    recommendation: str
    is_overvalued: bool
    has_upcoming_earnings: bool
    earnings_date: Optional[date]
    earnings_time: Optional[str]
    pe_ttm: float
    ps_ttm: float
    eps_ttm: float
    market_cap: float
    sma50: float
    sma200: float
    golden_cross: bool
    golden_cross_days: int
    is_trending_up: bool
    computed_at: datetime

    model_config = {"from_attributes": True}
