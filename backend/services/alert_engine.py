import logging
from datetime import datetime, timedelta, date, time as dtime, timezone

from sqlalchemy.orm import Session

from backend.models.events import EarningsEvent, FOMCEvent, AlertBanner
from backend.models.news import NewsItem
from backend.models.scores import RecommendationScore

logger = logging.getLogger(__name__)

ET_OFFSET = timedelta(hours=-4)  # EDT (UTC-4); adjust to -5 for EST


def _et_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None) + ET_OFFSET


def _banner_exists(ticker: str | None, alert_type: str, db: Session) -> bool:
    q = db.query(AlertBanner).filter(
        AlertBanner.alert_type == alert_type,
        AlertBanner.dismissed == False,  # noqa: E712
        AlertBanner.expires_at > datetime.utcnow(),
    )
    if ticker:
        q = q.filter(AlertBanner.ticker == ticker)
    return q.first() is not None


def _create_banner(ticker: str | None, alert_type: str, message: str, hours: float, db: Session) -> AlertBanner:
    banner = AlertBanner(
        ticker=ticker,
        alert_type=alert_type,
        message=message,
        expires_at=datetime.utcnow() + timedelta(hours=hours),
    )
    db.add(banner)
    db.commit()
    db.refresh(banner)
    return banner


def check_earnings_live(db: Session) -> list[AlertBanner]:
    now = _et_now()
    today = now.date()
    banners = []
    events = db.query(EarningsEvent).filter(EarningsEvent.report_date == today).all()
    for event in events:
        is_live = (
            (event.release_time == "BMO" and dtime(7, 30) <= now.time() <= dtime(9, 45)) or
            (event.release_time == "AMC" and dtime(16, 0) <= now.time() <= dtime(18, 30)) or
            (event.release_time == "TNS" and dtime(7, 0) <= now.time() <= dtime(19, 0))
        )
        if is_live and not _banner_exists(event.ticker, "earnings", db):
            b = _create_banner(
                event.ticker, "earnings",
                f"LIVE: {event.ticker} earnings releasing now — expect elevated volatility.",
                4.0, db,
            )
            banners.append(b)
    return banners


def check_fomc_live(db: Session) -> list[AlertBanner]:
    now = _et_now()
    today = now.date()
    event = db.query(FOMCEvent).filter(FOMCEvent.meeting_date == today).first()
    banners = []
    if event and dtime(13, 45) <= now.time() <= dtime(15, 30):
        if not _banner_exists(None, "fomc", db):
            b = _create_banner(
                None, "fomc",
                "LIVE: Federal Reserve rate decision expected at 2:00 PM ET — market-wide volatility risk.",
                2.0, db,
            )
            banners.append(b)
    return banners


def check_breaking_news(db: Session) -> list[AlertBanner]:
    cutoff = datetime.utcnow() - timedelta(minutes=15)
    recommended = {r.ticker for r in db.query(RecommendationScore).filter(
        RecommendationScore.recommendation.in_(["strong_buy", "buy"])
    ).all()}

    banners = []
    recent = db.query(NewsItem).filter(
        NewsItem.inserted_at >= cutoff,
        NewsItem.ticker.in_(recommended),
    ).all()
    for item in recent:
        if item.sentiment_score < -0.4 or item.relevance_score > 0.85:
            if not _banner_exists(item.ticker, "news", db):
                b = _create_banner(
                    item.ticker, "news",
                    f"BREAKING ({item.ticker}): {item.headline[:200]}",
                    1.0, db,
                )
                banners.append(b)
    return banners


def evaluate_all_alerts(db: Session) -> list[AlertBanner]:
    new_banners: list[AlertBanner] = []
    new_banners.extend(check_earnings_live(db))
    new_banners.extend(check_fomc_live(db))
    new_banners.extend(check_breaking_news(db))
    return new_banners
