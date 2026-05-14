import io
import json
import logging
from pathlib import Path

import httpx
from lxml import html

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent / "data"
NASDAQ100_STABLE_PATH = DATA_DIR / "nasdaq100_stable.json"

# Mega-cap tickers to exclude unless in user watchlist
MEGA_CAP_EXCLUSIONS = {
    "AAPL", "MSFT", "GOOGL", "GOOG", "AMZN", "NVDA", "META", "TSLA",
    "BRK.A", "BRK.B", "JPM", "V", "MA", "UNH", "XOM", "LLY",
}


BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

FALLBACK_UNIVERSE_PATH = DATA_DIR / "fallback_universe.json"


async def fetch_nasdaq100_tickers() -> list[str]:
    url = "https://en.wikipedia.org/wiki/Nasdaq-100"
    try:
        async with httpx.AsyncClient(timeout=20, headers={"User-Agent": BROWSER_UA}) as client:
            r = await client.get(url)
            r.raise_for_status()
        tree = html.fromstring(r.content)
        tables = tree.xpath('//table[contains(@class,"wikitable")]')
        tickers = []
        for table in tables:
            rows = table.xpath('.//tr')
            for row in rows[1:]:
                cells = row.xpath('.//td')
                if len(cells) >= 2:
                    t = cells[1].text_content().strip()
                    if t and 1 <= len(t) <= 6 and t.isalpha():
                        tickers.append(t)
        if len(tickers) >= 80:
            DATA_DIR.mkdir(exist_ok=True)
            NASDAQ100_STABLE_PATH.write_text(json.dumps(tickers))
            return tickers
    except Exception as e:
        logger.warning(f"Nasdaq-100 Wikipedia fetch failed: {e}")

    if NASDAQ100_STABLE_PATH.exists():
        return json.loads(NASDAQ100_STABLE_PATH.read_text())
    return []


async def fetch_etf_holdings_csv(etf_url: str, cache_path: Path) -> list[str]:
    try:
        async with httpx.AsyncClient(timeout=30, headers={"User-Agent": BROWSER_UA}) as client:
            r = await client.get(etf_url, follow_redirects=True)
            r.raise_for_status()
        tickers = []
        lines = r.text.splitlines()
        header_found = False
        ticker_col = -1
        for line in lines:
            cols = [c.strip().strip('"') for c in line.split(",")]
            if not header_found:
                for i, c in enumerate(cols):
                    if c.lower() in ("ticker", "symbol"):
                        ticker_col = i
                        header_found = True
                        break
                continue
            if ticker_col >= 0 and len(cols) > ticker_col:
                t = cols[ticker_col].strip()
                if t and 1 <= len(t) <= 6 and not t.startswith("-"):
                    tickers.append(t)
        if len(tickers) >= 20:
            cache_path.parent.mkdir(exist_ok=True)
            cache_path.write_text(json.dumps(tickers))
            return tickers
    except Exception as e:
        logger.warning(f"ETF CSV fetch failed for {etf_url}: {e}")

    if cache_path.exists():
        return json.loads(cache_path.read_text())
    return []


async def fetch_russell2000_growth() -> list[str]:
    return await fetch_etf_holdings_csv(
        "https://www.ishares.com/us/products/239786/ishares-russell-2000-growth-etf"
        "/1467271812596.ajax?fileType=csv&fileName=IWO_holdings&dataType=fund",
        DATA_DIR / "iwo_holdings.json",
    )


async def fetch_russell_midcap_growth() -> list[str]:
    return await fetch_etf_holdings_csv(
        "https://www.ishares.com/us/products/239764/ishares-russell-mid-cap-growth-etf"
        "/1467271812596.ajax?fileType=csv&fileName=IWP_holdings&dataType=fund",
        DATA_DIR / "iwp_holdings.json",
    )


async def fetch_pave_holdings() -> list[str]:
    return await fetch_etf_holdings_csv(
        "https://www.globalxetfs.com/funds/pave/",
        DATA_DIR / "pave_holdings.json",
    )


def merge_universe(
    *ticker_lists: list[str],
    watchlist: list[str] | None = None,
    exclude_mega_caps: bool = True,
) -> list[str]:
    combined: set[str] = set()
    for lst in ticker_lists:
        combined.update(t.upper() for t in lst if t)

    if watchlist:
        combined.update(t.upper() for t in watchlist if t)

    if exclude_mega_caps:
        combined -= MEGA_CAP_EXCLUSIONS
        if watchlist:
            for t in watchlist:
                combined.add(t.upper())

    return sorted(combined)
