from datetime import datetime, date
from sqlalchemy import String, Float, Boolean, Date, DateTime, Integer, UniqueConstraint, ForeignKey, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Stock(Base):
    __tablename__ = "stocks"

    ticker: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), default="")
    sector: Mapped[str] = mapped_column(String(100), default="")
    industry: Mapped[str] = mapped_column(String(100), default="")
    market_cap: Mapped[float] = mapped_column(Float, default=0.0)
    source: Mapped[str] = mapped_column(String(50), default="watchlist")
    in_watchlist: Mapped[bool] = mapped_column(Boolean, default=False)
    excluded: Mapped[bool] = mapped_column(Boolean, default=False)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    price_bars: Mapped[list["PriceBar"]] = relationship(back_populates="stock", cascade="all, delete-orphan")
    sma_snapshot: Mapped["SMASnapshot | None"] = relationship(back_populates="stock", uselist=False, cascade="all, delete-orphan")


class PriceBar(Base):
    __tablename__ = "price_bars"
    __table_args__ = (UniqueConstraint("ticker", "bar_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(20), ForeignKey("stocks.ticker", ondelete="CASCADE"))
    bar_date: Mapped[date] = mapped_column(Date)
    open: Mapped[float] = mapped_column(Float)
    high: Mapped[float] = mapped_column(Float)
    low: Mapped[float] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)
    volume: Mapped[float] = mapped_column(Float)

    stock: Mapped["Stock"] = relationship(back_populates="price_bars")


class SMASnapshot(Base):
    __tablename__ = "sma_snapshots"

    ticker: Mapped[str] = mapped_column(String(20), ForeignKey("stocks.ticker", ondelete="CASCADE"), primary_key=True)
    sma50_current: Mapped[float] = mapped_column(Float, default=0.0)
    sma200_current: Mapped[float] = mapped_column(Float, default=0.0)
    sma50_slope_63d: Mapped[float] = mapped_column(Float, default=0.0)
    is_trending_up: Mapped[bool] = mapped_column(Boolean, default=False)
    golden_cross: Mapped[bool] = mapped_column(Boolean, default=False)
    golden_cross_days: Mapped[int] = mapped_column(Integer, default=-1)
    trend_score: Mapped[float] = mapped_column(Float, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    stock: Mapped["Stock"] = relationship(back_populates="sma_snapshot")
