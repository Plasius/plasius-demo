"""
News fetcher — uses Finnhub company-news (already rate-limited, free tier 60 RPM).
Sentiment scored locally via VADER (no extra API calls, no daily quota).

Strategy: fetch last 7 days of news for the top 300 scored stocks + all watchlist
stocks. Skips tickers with no scores (no price data yet). Deduplicates by URL.
"""
import asyncio
import logging
from datetime import datetime, timedelta

from backend.database import SessionLocal
from backend.models.stock import Stock
from backend.models.news import NewsItem
from backend.models.scores import RecommendationScore
from backend.services.finnhub_client import get_company_news

logger = logging.getLogger(__name__)

MAX_TICKERS = 300  # per run — at ~1 call/sec this takes ~5 min


def _vader_sentiment(text: str) -> float:
    """Return compound sentiment score in [-1, +1] using VADER."""
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        return SentimentIntensityAnalyzer().polarity_scores(text)["compound"]
    except Exception:
        return 0.0


async def fetch_news_job() -> None:
    logger.info("fetch_news: starting")
    db = SessionLocal()
    try:
        # Watchlist always included
        watchlist = {
            s.ticker for s in db.query(Stock).filter_by(in_watchlist=True, excluded=False).all()
        }
        # Top scored stocks (have price data + scores)
        top_scored = [
            r.ticker for r in
            db.query(RecommendationScore)
            .order_by(RecommendationScore.composite_score.desc())
            .limit(MAX_TICKERS)
            .all()
        ]
    finally:
        db.close()

    # Watchlist first, then top scored (deduplicated)
    tickers = list(watchlist) + [t for t in top_scored if t not in watchlist]
    tickers = tickers[:MAX_TICKERS]

    from_date = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")
    to_date   = datetime.utcnow().strftime("%Y-%m-%d")

    saved = 0
    for ticker in tickers:
        try:
            articles = await get_company_news(ticker, from_date, to_date)
            if not articles:
                continue

            db = SessionLocal()
            try:
                for article in articles[:15]:  # cap per ticker
                    url = article.get("url", "")
                    if not url:
                        continue
                    if db.query(NewsItem).filter_by(url=url, ticker=ticker).first():
                        continue

                    headline = (article.get("headline") or "")[:500]
                    summary  = (article.get("summary")  or "")[:2000]
                    text_for_sentiment = f"{headline}. {summary}".strip()
                    sentiment = _vader_sentiment(text_for_sentiment)

                    ts = article.get("datetime", 0)
                    pub_dt = datetime.utcfromtimestamp(ts) if ts else datetime.utcnow()

                    db.add(NewsItem(
                        ticker=ticker,
                        headline=headline,
                        summary=summary,
                        url=url[:1000],
                        source=article.get("source", ""),
                        sentiment_score=sentiment,
                        relevance_score=1.0,  # Finnhub returns per-ticker news so always relevant
                        published_at=pub_dt,
                    ))
                    saved += 1
                db.commit()
            finally:
                db.close()
        except Exception as e:
            logger.warning("fetch_news: failed for %s: %s", ticker, e)

        await asyncio.sleep(1.1)  # ~55/min — stay under Finnhub free tier

    logger.info("fetch_news: done — %d new items for %d tickers", saved, len(tickers))
