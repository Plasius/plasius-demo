import httpx
from backend.config import settings

BASE = "https://financialmodelingprep.com/api/v3"


async def _get(path: str, params: dict | None = None) -> dict | list:
    p = {"apikey": settings.fmp_api_key}
    if params:
        p.update(params)
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(f"{BASE}{path}", params=p)
        r.raise_for_status()
        return r.json()


async def get_ratios_ttm(ticker: str) -> dict:
    data = await _get(f"/ratios-ttm/{ticker}")
    return data[0] if isinstance(data, list) and data else {}


async def get_income_statement(ticker: str, period: str = "annual", limit: int = 2) -> list:
    data = await _get(f"/income-statement/{ticker}", {"period": period, "limit": limit})
    return data if isinstance(data, list) else []


async def get_sector_pe(exchange: str = "NASDAQ") -> list:
    from datetime import date
    today = date.today().isoformat()
    data = await _get("/sector_price_earning_ratio", {"date": today, "exchange": exchange})
    return data if isinstance(data, list) else []


async def get_company_profile(ticker: str) -> dict:
    data = await _get(f"/profile/{ticker}")
    return data[0] if isinstance(data, list) and data else {}


async def get_earnings_surprises(ticker: str) -> list:
    data = await _get(f"/earnings-surprises/{ticker}")
    return data if isinstance(data, list) else []
