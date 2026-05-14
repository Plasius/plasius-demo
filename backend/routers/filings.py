from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.filings import SECFiling, FilingSummary

router = APIRouter(prefix="/filings", tags=["filings"])


class FilingSchema(BaseModel):
    id: int
    ticker: str
    accession_number: str
    form_type: str
    filed_date: str
    period_of_report: str
    summary: str | None = None
    key_risks: str | None = None
    revenue_trend: str | None = None
    guidance: str | None = None
    investment_relevance: str | None = None

    model_config = {"from_attributes": True}


@router.get("/{ticker}", response_model=list[FilingSchema])
def get_filings(ticker: str, limit: int = Query(default=4, le=10), db: Session = Depends(get_db)):
    filings = (
        db.query(SECFiling)
        .filter_by(ticker=ticker.upper())
        .order_by(SECFiling.filed_date.desc())
        .limit(limit)
        .all()
    )
    result = []
    for f in filings:
        summary_row = db.query(FilingSummary).filter_by(accession_number=f.accession_number).first()
        result.append(FilingSchema(
            id=f.id,
            ticker=f.ticker,
            accession_number=f.accession_number,
            form_type=f.form_type,
            filed_date=f.filed_date.isoformat(),
            period_of_report=f.period_of_report,
            summary=summary_row.summary if summary_row else None,
            key_risks=summary_row.key_risks if summary_row else None,
            revenue_trend=summary_row.revenue_trend if summary_row else None,
            guidance=summary_row.guidance if summary_row else None,
            investment_relevance=summary_row.investment_relevance if summary_row else None,
        ))
    return result
