from datetime import datetime, date
from sqlalchemy import String, DateTime, Date, Integer, Text, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class SECFiling(Base):
    __tablename__ = "sec_filings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(20), ForeignKey("stocks.ticker", ondelete="CASCADE"), index=True)
    accession_number: Mapped[str] = mapped_column(String(50), unique=True)
    form_type: Mapped[str] = mapped_column(String(20))
    filed_date: Mapped[date] = mapped_column(Date)
    period_of_report: Mapped[str] = mapped_column(String(20), default="")
    document_url: Mapped[str] = mapped_column(String(1000), default="")
    fetched_text: Mapped[bool] = mapped_column(Boolean, default=False)
    inserted_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class FilingSummary(Base):
    __tablename__ = "filing_summaries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    accession_number: Mapped[str] = mapped_column(String(50), ForeignKey("sec_filings.accession_number", ondelete="CASCADE"), unique=True)
    ticker: Mapped[str] = mapped_column(String(20), index=True)
    form_type: Mapped[str] = mapped_column(String(20))
    summary: Mapped[str] = mapped_column(Text, default="")
    key_risks: Mapped[str] = mapped_column(Text, default="")
    revenue_trend: Mapped[str] = mapped_column(String(50), default="")
    guidance: Mapped[str] = mapped_column(Text, default="")
    investment_relevance: Mapped[str] = mapped_column(Text, default="")
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
