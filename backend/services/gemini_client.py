import json
import logging
import re

import google.generativeai as genai

from backend.config import settings

logger = logging.getLogger(__name__)
MODEL_NAME = "gemini-1.5-flash"
_model = None


def configure() -> None:
    global _model
    if settings.gemini_api_key:
        genai.configure(api_key=settings.gemini_api_key)
        _model = genai.GenerativeModel(MODEL_NAME)


def _parse_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    return {}


async def summarize_filing(filing_text: str, ticker: str, form_type: str) -> dict:
    if _model is None:
        return {}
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
        response = _model.generate_content(prompt)
        return _parse_json(response.text)
    except Exception as e:
        logger.error(f"Gemini filing summary failed for {ticker}: {e}")
        return {}


async def generate_bull_bear_analysis(
    ticker: str,
    company_name: str,
    sector: str,
    recent_headlines: list[str],
    filing_summary: str,
    pe_ttm: float,
    ps_ttm: float,
    price_trend: str,
) -> dict:
    if _model is None:
        return {}
    headlines = "\n".join(f"- {h}" for h in recent_headlines[:8])
    prompt = f"""You are a growth-stock equity analyst covering emerging and less-mainstream US companies.
Your target reader is a buy-and-hold investor with a 3-6 month horizon who wants to find high-potential
companies before they become household names. Be direct and insightful — avoid generic commentary.

Stock: {ticker} ({company_name})
Sector: {sector}
P/E TTM: {pe_ttm:.1f if pe_ttm else "N/A"}
P/S TTM: {ps_ttm:.1f if ps_ttm else "N/A"}
Price trend: {price_trend}
Recent headlines:
{headlines}
Filing summary: {filing_summary}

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
        response = _model.generate_content(prompt)
        return _parse_json(response.text)
    except Exception as e:
        logger.error(f"Gemini bull/bear failed for {ticker}: {e}")
        return {}
