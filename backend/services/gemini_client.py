import json
import logging
import re

from backend.config import settings

logger = logging.getLogger(__name__)
MODEL_NAME    = "gemini-2.5-flash"
MODEL_PREMIUM = MODEL_NAME
MODEL_BATCH   = MODEL_NAME
_client = None


def configure() -> None:
    global _client
    if settings.gemini_api_key:
        from google import genai
        _client = genai.Client(api_key=settings.gemini_api_key)


def _parse_json(text: str) -> dict:
    # Strip markdown fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text.strip())
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    return {}


async def summarize_filing(filing_text: str, ticker: str, form_type: str, model: str | None = None) -> dict:
    if _client is None:
        return {}
    use_model = model or MODEL_NAME
    prompt = f"""You are a senior equity research analyst covering emerging growth companies.
Analyze this {form_type} filing for {ticker}.

Filing text (condensed):
{filing_text[:55000]}

Return a JSON object with exactly these keys:
- "summary": 3-4 sentence executive summary of the business state
- "key_risks": array of 3-5 most material risk factors as short strings
- "revenue_trend": one of "accelerating", "stable", "decelerating", "declining"
- "guidance": management forward guidance in 1-2 sentences (or "not provided")
- "investment_relevance": 2-3 sentences on what this means for a buy-and-hold investor with a 3-6 month horizon

Respond with valid JSON only, no markdown fences."""

    try:
        response = _client.models.generate_content(model=use_model, contents=prompt)
        return _parse_json(response.text)
    except Exception as e:
        logger.error("Gemini filing summary failed for %s: %s", ticker, e)
        return {}


async def generate_bull_bear_analysis(  # noqa: PLR0913
    ticker: str,
    company_name: str,
    sector: str,
    recent_headlines: list[str],
    filing_summary: str,
    pe_ttm: float,
    ps_ttm: float,
    price_trend: str,
    model: str | None = None,
) -> dict:
    if _client is None:
        return {}
    use_model = model or MODEL_NAME

    headlines = "\n".join(f"- {h}" for h in recent_headlines[:8]) or "No recent headlines."
    pe_str = f"{pe_ttm:.1f}" if pe_ttm and pe_ttm > 0 else "N/A"
    ps_str = f"{ps_ttm:.1f}" if ps_ttm and ps_ttm > 0 else "N/A"

    prompt = f"""You are a growth-stock equity analyst covering emerging and less-mainstream US companies.
Your target reader is a buy-and-hold investor with a 3-6 month horizon who wants to find high-potential
companies before they become household names. Be direct and insightful — avoid generic commentary.

Stock: {ticker} ({company_name})
Sector: {sector}
P/E TTM: {pe_str}
P/S TTM: {ps_str}
Price trend: {price_trend}
Recent headlines:
{headlines}
Filing summary: {filing_summary or "Not available."}

Return a JSON object with exactly these keys:
- "bull_case": 150-200 word bull thesis focused on specific growth drivers
- "bear_case": 150-200 word bear thesis with specific risks
- "thesis": 50-word overall stance (honest — could be bullish, neutral, or cautious)
- "key_catalysts": array of 3-4 specific upcoming catalysts with timeframes
- "key_risks": array of 3-4 primary risks
- "time_horizon": "3 months" | "6 months" | "12 months"
- "confidence": "low" | "medium" | "high"

Respond with valid JSON only, no markdown fences."""

    try:
        response = _client.models.generate_content(model=use_model, contents=prompt)
        return _parse_json(response.text)
    except Exception as e:
        logger.error("Gemini bull/bear failed for %s: %s", ticker, e)
        return {}
