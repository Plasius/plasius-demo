import logging

from backend.database import SessionLocal
from backend.services.alert_engine import evaluate_all_alerts

logger = logging.getLogger(__name__)


async def evaluate_alerts_job() -> None:
    db = SessionLocal()
    try:
        new_banners = evaluate_all_alerts(db)
        if new_banners:
            logger.info(f"evaluate_alerts: {len(new_banners)} new alert(s) created")
    finally:
        db.close()
