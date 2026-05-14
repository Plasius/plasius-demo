"""Seed hardcoded FOMC meeting dates for 2025 and 2026."""
import logging
from datetime import date

from backend.database import SessionLocal
from backend.models.events import FOMCEvent

logger = logging.getLogger(__name__)

# Confirmed 2025 FOMC meeting end-dates (decision day)
# Source: federalreserve.gov/monetarypolicy/fomccalendars.htm
FOMC_DATES = [
    # 2025
    (date(2025, 1, 29),  "Jan 28–29, 2025"),
    (date(2025, 3, 19),  "Mar 18–19, 2025"),
    (date(2025, 5, 7),   "May 6–7, 2025"),
    (date(2025, 6, 18),  "Jun 17–18, 2025"),
    (date(2025, 7, 30),  "Jul 29–30, 2025"),
    (date(2025, 9, 17),  "Sep 16–17, 2025"),
    (date(2025, 10, 29), "Oct 28–29, 2025"),
    (date(2025, 12, 10), "Dec 9–10, 2025"),
    # 2026 (projected)
    (date(2026, 1, 28),  "Jan 27–28, 2026"),
    (date(2026, 3, 18),  "Mar 17–18, 2026"),
    (date(2026, 5, 6),   "May 5–6, 2026"),
    (date(2026, 6, 17),  "Jun 16–17, 2026"),
    (date(2026, 7, 29),  "Jul 28–29, 2026"),
    (date(2026, 9, 16),  "Sep 15–16, 2026"),
    (date(2026, 10, 28), "Oct 27–28, 2026"),
    (date(2026, 12, 9),  "Dec 8–9, 2026"),
]


def seed_fomc_dates() -> None:
    """Insert any FOMC dates not already in the DB."""
    db = SessionLocal()
    try:
        added = 0
        for meeting_date, description in FOMC_DATES:
            if not db.query(FOMCEvent).filter_by(meeting_date=meeting_date).first():
                db.add(FOMCEvent(meeting_date=meeting_date, description=description))
                added += 1
        if added:
            db.commit()
            logger.info("seed_fomc: added %d FOMC dates", added)
    finally:
        db.close()
