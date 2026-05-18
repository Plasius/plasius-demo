from datetime import datetime
from sqlalchemy import String, Float, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class RecommendationScore(Base):
    __tablename__ = "recommendation_scores"

    ticker: Mapped[str] = mapped_column(String(20), ForeignKey("stocks.ticker", ondelete="CASCADE"), primary_key=True)
    current_price: Mapped[float] = mapped_column(Float, default=0.0)
    trend_score: Mapped[float] = mapped_column(Float, default=0.0)
    valuation_score: Mapped[float] = mapped_column(Float, default=0.0)
    news_score: Mapped[float] = mapped_column(Float, default=0.5)
    filing_score: Mapped[float] = mapped_column(Float, default=0.5)
    composite_score: Mapped[float] = mapped_column(Float, default=0.0)
    is_overvalued: Mapped[bool] = mapped_column(Boolean, default=False)
    recommendation: Mapped[str] = mapped_column(String(30), default="not_recommended")
    has_upcoming_earnings: Mapped[bool] = mapped_column(Boolean, default=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
