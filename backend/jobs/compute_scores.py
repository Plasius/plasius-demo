import logging

from backend.database import SessionLocal
from backend.services.scoring import score_all

logger = logging.getLogger(__name__)


async def compute_scores_job() -> None:
    logger.info("compute_scores: starting")
    db = SessionLocal()
    try:
        n = score_all(db)
        logger.info(f"compute_scores: scored {n} stocks")
    finally:
        db.close()
