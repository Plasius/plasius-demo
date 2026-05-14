"""
Seed macro-economic event calendar for 2025–2026.

Sources:
  - CPI/PPI/NFP/PCE/GDP: BLS and BEA release schedules
  - FOMC Minutes: Fed releases ~3 weeks after each meeting
  - Dates are confirmed or projected based on historical patterns.

Run automatically on startup from main.py.
"""
import logging
from datetime import date

from backend.database import SessionLocal
from backend.models.events import MacroEvent

logger = logging.getLogger(__name__)

# (event_date, event_type, title, description, impact)
MACRO_EVENTS: list[tuple] = [

    # ── FOMC MINUTES ──────────────────────────────────────────────────────────
    # Released ~3 weeks after each FOMC meeting decision
    (date(2026, 5, 27),  "fomc_minutes", "FOMC Minutes — May meeting",    "Fed releases minutes from May 5–6 meeting", "high"),
    (date(2026, 7,  8),  "fomc_minutes", "FOMC Minutes — Jun meeting",    "Fed releases minutes from Jun 16–17 meeting", "high"),
    (date(2026, 8, 19),  "fomc_minutes", "FOMC Minutes — Jul meeting",    "Fed releases minutes from Jul 28–29 meeting", "high"),
    (date(2026, 10,  7), "fomc_minutes", "FOMC Minutes — Sep meeting",    "Fed releases minutes from Sep 15–16 meeting", "high"),
    (date(2026, 11, 18), "fomc_minutes", "FOMC Minutes — Oct meeting",    "Fed releases minutes from Oct 27–28 meeting", "high"),

    # ── CPI — Consumer Price Index (BLS) ─────────────────────────────────────
    # Released ~2nd Wednesday of month, covering prior month
    (date(2026, 6, 10),  "cpi", "CPI — May 2026",  "BLS Consumer Price Index for May 2026", "high"),
    (date(2026, 7, 15),  "cpi", "CPI — Jun 2026",  "BLS Consumer Price Index for Jun 2026", "high"),
    (date(2026, 8, 12),  "cpi", "CPI — Jul 2026",  "BLS Consumer Price Index for Jul 2026", "high"),
    (date(2026, 9, 10),  "cpi", "CPI — Aug 2026",  "BLS Consumer Price Index for Aug 2026", "high"),
    (date(2026, 10, 14), "cpi", "CPI — Sep 2026",  "BLS Consumer Price Index for Sep 2026", "high"),
    (date(2026, 11, 12), "cpi", "CPI — Oct 2026",  "BLS Consumer Price Index for Oct 2026", "high"),
    (date(2026, 12, 10), "cpi", "CPI — Nov 2026",  "BLS Consumer Price Index for Nov 2026", "high"),

    # ── PPI — Producer Price Index (BLS) ─────────────────────────────────────
    # Released 1–2 days before CPI typically
    (date(2026, 6,  9),  "ppi", "PPI — May 2026",  "BLS Producer Price Index for May 2026", "medium"),
    (date(2026, 7, 14),  "ppi", "PPI — Jun 2026",  "BLS Producer Price Index for Jun 2026", "medium"),
    (date(2026, 8, 11),  "ppi", "PPI — Jul 2026",  "BLS Producer Price Index for Jul 2026", "medium"),
    (date(2026, 9,  9),  "ppi", "PPI — Aug 2026",  "BLS Producer Price Index for Aug 2026", "medium"),
    (date(2026, 10, 13), "ppi", "PPI — Sep 2026",  "BLS Producer Price Index for Sep 2026", "medium"),
    (date(2026, 11, 12), "ppi", "PPI — Oct 2026",  "BLS Producer Price Index for Oct 2026", "medium"),
    (date(2026, 12,  9), "ppi", "PPI — Nov 2026",  "BLS Producer Price Index for Nov 2026", "medium"),

    # ── NFP — Non-Farm Payrolls / Jobs Report (BLS) ──────────────────────────
    # Released first Friday of each month
    (date(2026, 6,  5),  "nfp", "Jobs Report — May 2026", "BLS Non-Farm Payrolls for May 2026", "high"),
    (date(2026, 7, 10),  "nfp", "Jobs Report — Jun 2026", "BLS Non-Farm Payrolls for Jun 2026 (delayed from Jul 3 due to July 4)", "high"),
    (date(2026, 8,  7),  "nfp", "Jobs Report — Jul 2026", "BLS Non-Farm Payrolls for Jul 2026", "high"),
    (date(2026, 9,  4),  "nfp", "Jobs Report — Aug 2026", "BLS Non-Farm Payrolls for Aug 2026", "high"),
    (date(2026, 10,  2), "nfp", "Jobs Report — Sep 2026", "BLS Non-Farm Payrolls for Sep 2026", "high"),
    (date(2026, 11,  6), "nfp", "Jobs Report — Oct 2026", "BLS Non-Farm Payrolls for Oct 2026", "high"),
    (date(2026, 12,  4), "nfp", "Jobs Report — Nov 2026", "BLS Non-Farm Payrolls for Nov 2026", "high"),

    # ── PCE — Personal Consumption Expenditures (BEA) ────────────────────────
    # Fed's preferred inflation gauge — released last Friday of month
    (date(2026, 5, 29),  "pce", "PCE — Apr 2026",  "BEA Personal Consumption Expenditures for Apr 2026 (Fed's preferred inflation gauge)", "high"),
    (date(2026, 6, 26),  "pce", "PCE — May 2026",  "BEA Personal Consumption Expenditures for May 2026", "high"),
    (date(2026, 7, 31),  "pce", "PCE — Jun 2026",  "BEA Personal Consumption Expenditures for Jun 2026", "high"),
    (date(2026, 8, 28),  "pce", "PCE — Jul 2026",  "BEA Personal Consumption Expenditures for Jul 2026", "high"),
    (date(2026, 9, 25),  "pce", "PCE — Aug 2026",  "BEA Personal Consumption Expenditures for Aug 2026", "high"),
    (date(2026, 10, 30), "pce", "PCE — Sep 2026",  "BEA Personal Consumption Expenditures for Sep 2026", "high"),
    (date(2026, 11, 25), "pce", "PCE — Oct 2026",  "BEA Personal Consumption Expenditures for Oct 2026", "high"),
    (date(2026, 12, 23), "pce", "PCE — Nov 2026",  "BEA Personal Consumption Expenditures for Nov 2026", "high"),

    # ── GDP — Gross Domestic Product advance estimate (BEA) ──────────────────
    # Advance estimate released ~4 weeks after quarter end
    (date(2026, 7, 30),  "gdp", "GDP Q2 2026 — Advance",  "BEA advance estimate for Q2 2026 GDP growth", "high"),
    (date(2026, 10, 29), "gdp", "GDP Q3 2026 — Advance",  "BEA advance estimate for Q3 2026 GDP growth", "high"),

    # ── RETAIL SALES (Census Bureau) ─────────────────────────────────────────
    # Released ~2 weeks after month end, mid-month
    (date(2026, 6, 16),  "retail_sales", "Retail Sales — May 2026", "Census Bureau retail sales data for May 2026", "medium"),
    (date(2026, 7, 16),  "retail_sales", "Retail Sales — Jun 2026", "Census Bureau retail sales data for Jun 2026", "medium"),
    (date(2026, 8, 14),  "retail_sales", "Retail Sales — Jul 2026", "Census Bureau retail sales data for Jul 2026", "medium"),
    (date(2026, 9, 15),  "retail_sales", "Retail Sales — Aug 2026", "Census Bureau retail sales data for Aug 2026", "medium"),
    (date(2026, 10, 15), "retail_sales", "Retail Sales — Sep 2026", "Census Bureau retail sales data for Sep 2026", "medium"),
    (date(2026, 11, 17), "retail_sales", "Retail Sales — Oct 2026", "Census Bureau retail sales data for Oct 2026", "medium"),
    (date(2026, 12, 15), "retail_sales", "Retail Sales — Nov 2026", "Census Bureau retail sales data for Nov 2026", "medium"),
]


def seed_macro_events() -> None:
    """Insert macro events not already in the DB (idempotent by date+type)."""
    db = SessionLocal()
    try:
        added = 0
        for event_date, event_type, title, description, impact in MACRO_EVENTS:
            exists = db.query(MacroEvent).filter_by(
                event_date=event_date, event_type=event_type
            ).first()
            if not exists:
                db.add(MacroEvent(
                    event_date=event_date,
                    event_type=event_type,
                    title=title,
                    description=description,
                    impact=impact,
                ))
                added += 1
        if added:
            db.commit()
            logger.info("seed_macro_events: added %d events", added)
    finally:
        db.close()
