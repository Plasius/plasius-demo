import asyncio
import logging
from datetime import datetime

from backend.database import SessionLocal
from backend.models.stock import Stock
from backend.models.news import NewsItem
from backend.services.marketaux_client import get_news_for_tickers, get_market_news

logger = logging.getLogger(__name__)


def _parse_sentiment(entities: list, ticker: str) -> tuple[float, float]:
    for ent in entities:
        if ent.get("symbol", "").upper() == ticker.upper():
            return (
                float(ent.get("sentiment_score", 0) or 0),
                float(ent.get("relevance_score", 0) or 0),
            )
    return 0.0, 0.0


async def fetch_news_job() -> None:
    logger.info("fetch_news: starting")
    db = SessionLocal()
    try:
        tickers = [s.ticker for s in db.query(Stock).filter_by(excluded=False).all()]
    finally:
        db.close()

    # Batch 30 tickers per call
    batches = [tickers[i:i+30] for i in range(0, len(tickers), 30)]
    for batch in batches:
        try:
            articles = await get_news_for_tickers(batch, limit=10)
            db = SessionLocal()
            try:
                for article in articles:
                    entities = article.get("entities", [])
                    for ent in entities:
                        tkr = ent.get("symbol", "").upper()
                        if not tkr or tkr not in batch:
                            continue
                        url = article.get("url", "")
                        if db.query(NewsItem).filter_by(url=url, ticker=tkr).first():
                            continue
                        pub = article.get("published_at", "")
                        try:
                            pub_dt = datetime.fromisoformat(pub.replace("Z", "+00:00")).replace(tzinfo=None)
                        except Exception:
                            pub_dt = datetime.utcnow()
                        sentiment, relevance = _parse_sentiment(entities, tkr)
                        db.add(NewsItem(
                            ticker=tkr,
                            headline=article.get("title", "")[:500],
                            summary=article.get("description", "")[:2000],
                            url=url[:1000],
                            source=article.get("source", ""),
                            sentiment_score=sentiment,
                            relevance_score=relevance,
                            published_at=pub_dt,
                        ))
                db.commit()
            finally:
                db.close()
        except Exception as e:
            logger.warning(f"fetch_news: batch failed: {e}")
        await asyncio.sleep(1)

    logger.info("fetch_news: done")
