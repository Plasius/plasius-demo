from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.events import EarningsEvent, FOMCEvent
from backend.models.stock import Stock

router = APIRouter(prefix="/events", tags=["events"])


class EarningsSchema(BaseModel):
    ticker: str
    report_date: date
    release_time: str
    estimate_eps: float
    fiscal_quarter: str

    model_config = {"from_attributes": True}


class FOMCSchema(BaseModel):
    meeting_date: date
    description: str

    model_config = {"from_attributes": True}


class EventsResponse(BaseModel):
    earnings: list[EarningsSchema]
    fomc: list[FOMCSchema]


@router.get("", response_model=EventsResponse)
def get_events(
    days_ahead: int = Query(default=60, le=120),
    watchlist_only: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    cutoff = date.today() + timedelta(days=days_ahead)
    earnings_q = (
        db.query(EarningsEvent)
        .filter(EarningsEvent.report_date >= date.today(), EarningsEvent.report_date <= cutoff)
    )
    if watchlist_only:
        watchlist_tickers = {
            s.ticker for s in db.query(Stock).filter_by(in_watchlist=True).all()
        }
        earnings = (
            earnings_q
            .filter(EarningsEvent.ticker.in_(watchlist_tickers))
            .order_by(EarningsEvent.report_date.asc())
            .all()
        ) if watchlist_tickers else []
    else:
        earnings = earnings_q.order_by(EarningsEvent.report_date.asc()).all()
    fomc = (
        db.query(FOMCEvent)
        .filter(FOMCEvent.meeting_date >= date.today(), FOMCEvent.meeting_date <= cutoff)
        .order_by(FOMCEvent.meeting_date.asc())
        .all()
    )
    return EventsResponse(earnings=earnings, fomc=fomc)
