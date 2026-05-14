import httpx
from backend.config import settings

BASE = "https://api.marketaux.com/v1"


async def _get(path: str, params: dict) -> dict:
    params["api_token"] = settings.marketaux_api_key
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(f"{BASE}{path}", params=params)
        r.raise_for_status()
        return r.json()


async def get_news_for_tickers(tickers: list[str], limit: int = 10) -> list[dict]:
    """Batch up to 30 tickers per call to conserve daily budget."""
    symbols = ",".join(tickers[:30])
    data = await _get("/news/all", {
        "symbols": symbols,
        "filter_entities": "true",
        "language": "en",
        "limit": limit,
        "sort": "published_at",
    })
    return data.get("data", [])


async def get_market_news(limit: int = 20) -> list[dict]:
    data = await _get("/news/all", {
        "countries": "us",
        "filter_entities": "true",
        "language": "en",
        "limit": limit,
        "sort": "published_at",
    })
    return data.get("data", [])
