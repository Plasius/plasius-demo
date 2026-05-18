import httpx
from backend.config import settings
from backend.services.rate_limiter import finnhub_limiter

BASE = "https://finnhub.io/api/v1"


async def _get(path: str, params: dict) -> dict | list:
    if finnhub_limiter is not None:
        await finnhub_limiter.acquire()
    params["token"] = settings.finnhub_api_key
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(f"{BASE}{path}", params=params)
        r.raise_for_status()
        return r.json()


async def get_quote(ticker: str) -> dict:
    return await _get("/quote", {"symbol": ticker})


async def get_candles(ticker: str, resolution: str, from_ts: int, to_ts: int) -> dict:
    return await _get("/stock/candle", {
        "symbol": ticker, "resolution": resolution,
        "from": from_ts, "to": to_ts,
    })


async def get_company_profile(ticker: str) -> dict:
    return await _get("/stock/profile2", {"symbol": ticker})


async def get_earnings_calendar(from_date: str, to_date: str) -> list:
    data = await _get("/calendar/earnings", {"from": from_date, "to": to_date})
    return data.get("earningsCalendar", []) if isinstance(data, dict) else []


async def get_ipo_calendar(from_date: str, to_date: str) -> list:
    data = await _get("/calendar/ipo", {"from": from_date, "to": to_date})
    return data.get("ipoCalendar", []) if isinstance(data, dict) else []


async def get_company_news(ticker: str, from_date: str, to_date: str) -> list:
    data = await _get("/company-news", {"symbol": ticker, "from": from_date, "to": to_date})
    return data if isinstance(data, list) else []
