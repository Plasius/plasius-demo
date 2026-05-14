import re
import json
import httpx
from pathlib import Path

from backend.services.rate_limiter import edgar_limiter

BASE = "https://data.sec.gov"
HEADERS = {"User-Agent": "Plasius plasius-app@users.noreply.com"}
CIK_CACHE_PATH = Path(__file__).parent.parent / "data" / "cik_lookup.json"

_cik_map: dict[str, str] = {}


async def _get(url: str) -> dict | list:
    await edgar_limiter.acquire()
    async with httpx.AsyncClient(timeout=30, headers=HEADERS) as client:
        r = await client.get(url)
        r.raise_for_status()
        return r.json()


async def load_cik_lookup() -> dict[str, str]:
    global _cik_map
    if _cik_map:
        return _cik_map
    if CIK_CACHE_PATH.exists():
        _cik_map = json.loads(CIK_CACHE_PATH.read_text())
        return _cik_map
    data = await _get("https://www.sec.gov/files/company_tickers.json")
    _cik_map = {v["ticker"]: str(v["cik_str"]).zfill(10) for v in data.values()}
    CIK_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CIK_CACHE_PATH.write_text(json.dumps(_cik_map))
    return _cik_map


async def get_company_cik(ticker: str) -> str | None:
    mapping = await load_cik_lookup()
    return mapping.get(ticker.upper())


async def get_recent_filings(cik: str, form_types: list[str] | None = None) -> list[dict]:
    if form_types is None:
        form_types = ["10-K", "10-Q"]
    padded = cik.zfill(10)
    data = await _get(f"{BASE}/submissions/CIK{padded}.json")
    recent = data.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    dates = recent.get("filingDate", [])
    accessions = recent.get("accessionNumber", [])
    periods = recent.get("reportDate", [])

    results = []
    for form, d, acc, per in zip(forms, dates, accessions, periods):
        if form in form_types:
            results.append({
                "form_type": form,
                "filed_date": d,
                "accession_number": acc,
                "period_of_report": per,
                "cik": padded,
            })
            if len(results) >= 4:
                break
    return results


async def get_filing_document_text(accession_number: str, cik: str) -> str:
    padded = cik.zfill(10)
    acc_clean = accession_number.replace("-", "")
    index_url = f"{BASE}/Archives/edgar/data/{int(padded)}/{acc_clean}/{accession_number}-index.json"
    try:
        index = await _get(index_url)
    except Exception:
        return ""

    primary_doc = ""
    for item in index.get("documents", []):
        if item.get("type") in ("10-K", "10-Q") or item.get("sequence") == "1":
            primary_doc = item.get("name", "")
            break

    if not primary_doc:
        return ""

    doc_url = f"{BASE}/Archives/edgar/data/{int(padded)}/{acc_clean}/{primary_doc}"
    await edgar_limiter.acquire()
    async with httpx.AsyncClient(timeout=60, headers=HEADERS) as client:
        r = await client.get(doc_url)
        if r.status_code != 200:
            return ""
        raw = r.text

    # Strip HTML tags
    clean = re.sub(r"<[^>]+>", " ", raw)
    clean = re.sub(r"\s+", " ", clean).strip()

    # Extract the most valuable SEC sections (Items 1, 1A, 7)
    sections = []
    for pattern in [
        r"Item\s+1[^A-Z].*?(?=Item\s+1A|Item\s+2|$)",
        r"Item\s+1A.*?(?=Item\s+1B|Item\s+2|$)",
        r"Item\s+7[^A-Z].*?(?=Item\s+7A|Item\s+8|$)",
    ]:
        m = re.search(pattern, clean, re.IGNORECASE | re.DOTALL)
        if m:
            sections.append(m.group(0)[:20000])

    return "\n\n".join(sections)[:60000] if sections else clean[:60000]
