from datetime import date, timedelta

from sqlalchemy.orm import Session

from backend.models.stock import Stock, SMASnapshot
from backend.models.fundamentals import FundamentalData, SectorMedian
from backend.models.scores import RecommendationScore
from backend.models.events import EarningsEvent
from backend.services.indicators import compute_trend_score, build_ohlcv_df

# Default sector medians if DB has none yet
FALLBACK_SECTOR_PE = 22.0
FALLBACK_SECTOR_PS = 3.5


def _get_sector_medians(sector: str, db: Session) -> tuple[float, float]:
    row = db.query(SectorMedian).filter_by(sector=sector).first()
    if row:
        return row.median_pe, row.median_ps
    return FALLBACK_SECTOR_PE, FALLBACK_SECTOR_PS


def compute_valuation_score(
    pe_ttm: float,
    ps_ttm: float,
    sector_pe: float,
    sector_ps: float,
) -> tuple[float, bool]:
    """Returns (valuation_score 0–1, is_overvalued bool)."""
    ref_pe = sector_pe if sector_pe > 0 else FALLBACK_SECTOR_PE
    ref_ps = sector_ps if sector_ps > 0 else FALLBACK_SECTOR_PS

    if pe_ttm > 0:
        pe_score = max(0.0, min(1.0, 1.0 - pe_ttm / (2.0 * ref_pe)))
    else:
        pe_score = 0.3  # negative earnings — neutral, not punished hard for growth stocks

    if ps_ttm > 0:
        ps_score = max(0.0, min(1.0, 1.0 - ps_ttm / (2.0 * ref_ps)))
    else:
        ps_score = 0.3

    valuation_score = 0.6 * pe_score + 0.4 * ps_score

    is_overvalued = (
        (pe_ttm > 0 and pe_ttm > 2.0 * ref_pe) or
        (ps_ttm > 0 and ps_ttm > 3.0 * ref_ps)
    )

    return round(valuation_score, 4), is_overvalued


def compute_composite_score(
    trend_score: float,
    valuation_score: float,
    is_overvalued: bool,
    has_upcoming_earnings: bool,
) -> float:
    score = 0.65 * trend_score + 0.35 * valuation_score
    if has_upcoming_earnings:
        score = min(1.0, score + 0.05)
    if is_overvalued:
        score = min(score, 0.45)
    return round(score, 4)


def score_label(composite: float) -> str:
    if composite >= 0.75:
        return "strong_buy"
    if composite >= 0.55:
        return "buy"
    if composite >= 0.40:
        return "watch"
    return "not_recommended"


def score_all(db: Session) -> int:
    """Score every stock in the universe. Returns count of scored stocks."""
    stocks = db.query(Stock).filter_by(excluded=False).all()
    upcoming_tickers = {
        e.ticker for e in db.query(EarningsEvent).filter(
            EarningsEvent.report_date >= date.today(),
            EarningsEvent.report_date <= date.today() + timedelta(days=14),
        ).all()
    }

    scored = 0
    for stock in stocks:
        if not stock.price_bars or len(stock.price_bars) < 200:
            continue

        df = build_ohlcv_df(stock.price_bars)
        if df.empty:
            continue

        tech = compute_trend_score(df["close"])

        # Update SMA snapshot
        snap = db.query(SMASnapshot).filter_by(ticker=stock.ticker).first()
        if snap is None:
            snap = SMASnapshot(ticker=stock.ticker)
            db.add(snap)
        snap.sma50_current = tech["sma50"]
        snap.sma200_current = tech["sma200"]
        snap.sma50_slope_63d = tech["sma50_slope_63d"]
        snap.is_trending_up = tech["is_trending_up"]
        snap.golden_cross = tech["golden_cross"]
        snap.trend_score = tech["trend_score"]

        fund = db.query(FundamentalData).filter_by(ticker=stock.ticker).first()
        if fund is None:
            # No fundamentals yet — use neutral valuation so trend still drives ranking
            val_score, overvalued = 0.5, False
        else:
            sector_pe, sector_ps = _get_sector_medians(stock.sector, db)
            val_score, overvalued = compute_valuation_score(fund.pe_ttm, fund.ps_ttm, sector_pe, sector_ps)

        has_earnings = stock.ticker in upcoming_tickers
        composite = compute_composite_score(tech["trend_score"], val_score, overvalued, has_earnings)

        rec = db.query(RecommendationScore).filter_by(ticker=stock.ticker).first()
        if rec is None:
            rec = RecommendationScore(ticker=stock.ticker)
            db.add(rec)
        rec.trend_score = tech["trend_score"]
        rec.valuation_score = val_score
        rec.composite_score = composite
        rec.is_overvalued = overvalued
        rec.recommendation = score_label(composite)
        rec.has_upcoming_earnings = has_earnings
        scored += 1

    db.commit()
    return scored
