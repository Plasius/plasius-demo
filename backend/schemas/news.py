from datetime import datetime
from pydantic import BaseModel


class NewsSchema(BaseModel):
    id: int
    ticker: str
    headline: str
    summary: str
    url: str
    source: str
    sentiment_score: float
    relevance_score: float
    published_at: datetime

    model_config = {"from_attributes": True}
