from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.events import FOMCEvent, MacroEvent

router = APIRouter(prefix="/events", tags=["events"])


class MacroEventSchema(BaseModel):
    id: int
    event_date: date
    event_type: str   # fomc, fomc_minutes, cpi, ppi, nfp, pce, gdp, retail_sales
    title: str
    description: str
    impact: str       # high | medium

    model_config = {"from_attributes": True}


class EventsResponse(BaseModel):
    events: list[MacroEventSchema]


@router.get("", response_model=EventsResponse)
def get_events(
    days_ahead: int = Query(default=90, le=180),
    db: Session = Depends(get_db),
):
    cutoff = date.today() + timedelta(days=days_ahead)
    today = date.today()

    # FOMC rate decisions (from legacy FOMCEvent table)
    fomc_rows = (
        db.query(FOMCEvent)
        .filter(FOMCEvent.meeting_date >= today, FOMCEvent.meeting_date <= cutoff)
        .order_by(FOMCEvent.meeting_date.asc())
        .all()
    )
    fomc_events = [
        MacroEventSchema(
            id=-(row.id),  # negative to avoid collisions with macro_events IDs
            event_date=row.meeting_date,
            event_type="fomc",
            title=f"FOMC Rate Decision — {row.description}",
            description="Federal Reserve interest rate decision and press conference",
            impact="high",
        )
        for row in fomc_rows
    ]

    # All other macro events
    macro_rows = (
        db.query(MacroEvent)
        .filter(MacroEvent.event_date >= today, MacroEvent.event_date <= cutoff)
        .order_by(MacroEvent.event_date.asc())
        .all()
    )

    all_events = fomc_events + [MacroEventSchema.model_validate(r) for r in macro_rows]
    all_events.sort(key=lambda e: e.event_date)

    return EventsResponse(events=all_events)
