import re
import json
import httpx
from pathlib import Path

from backend.services.rate_limiter import edgar_limiter

BASE = "https://data.sec.gov"           # submissions API
ARCHIVES = "https://www.sec.gov"       # actual document files
EFTS = "https://efts.sec.gov"          # full-text search / document lookup
HEADERS = {"User-Agent": "Plasius plasius-app@users.noreply.com"}
CIK_CACHE_PATH = Path(__file__).parent.parent / "data" / "cik_lookup.json"

_cik_map: dict[str, str] = {}


async def _throttle():
    """Acquire rate limiter token if limiter is initialized."""
    if edgar_limiter is not None:
        await edgar_limiter.acquire()


async def _get(url: str) -> dict | list:
    await _throttle()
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
    """Fetch the primary document text for a filing via EDGAR full-text search + Archives."""
    padded = cik.zfill(10)
    acc_clean = accession_number.replace("-", "")
    cik_int = int(padded)

    # Use efts.sec.gov to resolve the primary document filename (sequence=1)
    primary_doc = ""
    try:
        search_url = f"{EFTS}/LATEST/search-index?q=%22{accession_number}%22"
        await _throttle()
        async with httpx.AsyncClient(timeout=30, headers=HEADERS) as client:
            r = await client.get(search_url)
            if r.status_code == 200:
                hits = r.json().get("hits", {}).get("hits", [])
                fallback_doc = ""
                for hit in hits:
                    src = hit.get("_source", {})
                    form_type = src.get("file_type", "")
                    seq = src.get("sequence")
                    doc_id = hit.get("_id", "")
                    fname = doc_id.split(":", 1)[1] if ":" in doc_id else ""
                    # seq can be int 1 or string "1"
                    if str(seq) == "1" or form_type in ("10-K", "10-Q"):
                        primary_doc = fname
                        break
                    if not fallback_doc and fname:
                        fallback_doc = fname
                if not primary_doc:
                    primary_doc = fallback_doc
    except Exception:
        pass

    if not primary_doc:
        return ""

    doc_url = f"{ARCHIVES}/Archives/edgar/data/{cik_int}/{acc_clean}/{primary_doc}"
    await _throttle()
    async with httpx.AsyncClient(timeout=60, headers=HEADERS) as client:
        r = await client.get(doc_url)
        if r.status_code != 200:
            return ""
        raw = r.text

    # Strip HTML tags and decode common entities
    clean = re.sub(r"<[^>]+>", " ", raw)
    clean = clean.replace("&#8217;", "'").replace("&#8220;", '"').replace("&#8221;", '"').replace("&amp;", "&")
    clean = re.sub(r"\s+", " ", clean).strip()

    # Try to extract named SEC sections (Items 1, 1A, 7) — each must be substantial (>500 chars)
    # Use findall to get ALL occurrences and pick the longest one (body, not TOC entry)
    sections = []
    for pattern in [
        r"Item\s+1\.?\s+Business\b.*?(?=Item\s+1A|Item\s+2\b|$)",
        r"Item\s+1A\.?\s+Risk\s+Factors?\b.*?(?=Item\s+1B|Item\s+2\b|$)",
        r"Item\s+7\.?\s+Management.{0,60}Discussion.*?(?=Item\s+7A|Item\s+8\b|$)",
    ]:
        matches = re.findall(pattern, clean, re.IGNORECASE | re.DOTALL)
        # Pick the longest match (body, not TOC)
        best = max(matches, key=len) if matches else None
        if best and len(best) > 500:
            sections.append(best[:20000])

    if sections:
        return "\n\n".join(sections)[:60000]

    # Fallback: return the middle portion of the document (skip XML/HTML preamble)
    # Most XBRL filings have the actual business text after the first ~5000 chars
    start = max(0, len(clean) // 10)  # skip first 10% (usually metadata)
    return clean[start:start + 60000]
