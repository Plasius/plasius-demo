from datetime import datetime, date
from sqlalchemy import String, Float, DateTime, Date, Integer, Boolean, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class EarningsEvent(Base):
    __tablename__ = "earnings_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(20), ForeignKey("stocks.ticker", ondelete="CASCADE"), index=True)
    report_date: Mapped[date] = mapped_column(Date)
    release_time: Mapped[str] = mapped_column(String(10), default="TNS")  # BMO, AMC, TNS
    estimate_eps: Mapped[float] = mapped_column(Float, default=0.0)
    actual_eps: Mapped[float] = mapped_column(Float, default=0.0)
    fiscal_quarter: Mapped[str] = mapped_column(String(20), default="")


class FOMCEvent(Base):
    __tablename__ = "fomc_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    meeting_date: Mapped[date] = mapped_column(Date, unique=True)
    description: Mapped[str] = mapped_column(String(200), default="FOMC Rate Decision")


class MacroEvent(Base):
    """
    Macro-economic events that move markets broadly:
    CPI, PPI, NFP (jobs), PCE, GDP, FOMC Minutes, Retail Sales, etc.
    """
    __tablename__ = "macro_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_date: Mapped[date] = mapped_column(Date, index=True)
    event_type: Mapped[str] = mapped_column(String(30))   # cpi, ppi, nfp, pce, gdp, fomc_minutes, retail_sales
    title: Mapped[str] = mapped_column(String(200))       # "CPI — May 2026"
    description: Mapped[str] = mapped_column(String(400), default="")
    impact: Mapped[str] = mapped_column(String(10), default="high")  # high | medium


class AlertBanner(Base):
    __tablename__ = "alert_banners"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(20), nullable=True)
    alert_type: Mapped[str] = mapped_column(String(30))  # earnings, fomc, news
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    dismissed: Mapped[bool] = mapped_column(Boolean, default=False)
