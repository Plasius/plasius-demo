from datetime import datetime
from sqlalchemy import String, Float, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class FundamentalData(Base):
    __tablename__ = "fundamental_data"

    ticker: Mapped[str] = mapped_column(String(20), ForeignKey("stocks.ticker", ondelete="CASCADE"), primary_key=True)
    pe_ttm: Mapped[float] = mapped_column(Float, default=0.0)
    ps_ttm: Mapped[float] = mapped_column(Float, default=0.0)
    pb_ttm: Mapped[float] = mapped_column(Float, default=0.0)
    revenue_growth_yoy: Mapped[float] = mapped_column(Float, default=0.0)
    gross_margin: Mapped[float] = mapped_column(Float, default=0.0)
    eps_ttm: Mapped[float] = mapped_column(Float, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SectorMedian(Base):
    __tablename__ = "sector_medians"

    sector: Mapped[str] = mapped_column(String(100), primary_key=True)
    median_pe: Mapped[float] = mapped_column(Float, default=20.0)
    median_ps: Mapped[float] = mapped_column(Float, default=3.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
