from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.news import NewsItem
from backend.schemas.news import NewsSchema

router = APIRouter(prefix="/news", tags=["news"])


@router.get("", response_model=list[NewsSchema])
def get_news(
    ticker: str | None = Query(default=None),
    limit: int = Query(default=20, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(NewsItem)
    if ticker:
        q = q.filter_by(ticker=ticker.upper())
    return q.order_by(NewsItem.published_at.desc()).limit(limit).all()
