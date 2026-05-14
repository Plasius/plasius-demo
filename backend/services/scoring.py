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


BATCH_SIZE = 50  # process N stocks at a time to stay within RAM on small instances


def score_all(db: Session) -> int:
    """Score every stock in the universe. Returns count of scored stocks.

    Processes in batches to avoid loading all price bars into RAM at once.
    On a t4g.small (1.8 GB) with 500K+ price bars, loading everything at once
    causes OOM; batching keeps peak usage well under 400 MB.
    """
    from sqlalchemy import func as sqlfunc
    from backend.models.stock import PriceBar

    upcoming_tickers = {
        e.ticker for e in db.query(EarningsEvent).filter(
            EarningsEvent.report_date >= date.today(),
            EarningsEvent.report_date <= date.today() + timedelta(days=14),
        ).all()
    }

    # Pre-load bar counts so we can skip under-200 stocks without fetching bars
    bar_counts = {
        ticker: cnt for ticker, cnt in
        db.query(PriceBar.ticker, sqlfunc.count(PriceBar.id))
        .group_by(PriceBar.ticker)
        .all()
    }

    tickers = [
        s.ticker for s in db.query(Stock).filter_by(excluded=False)
        .with_entities(Stock.ticker).all()
        if bar_counts.get(s.ticker, 0) >= 200
    ]

    scored = 0
    for i in range(0, len(tickers), BATCH_SIZE):
        batch_tickers = tickers[i:i + BATCH_SIZE]

        # Load everything needed for this batch in 4 queries
        stocks_map = {
            s.ticker: s for s in
            db.query(Stock).filter(Stock.ticker.in_(batch_tickers)).all()
        }
        bars_map: dict[str, list] = {t: [] for t in batch_tickers}
        for bar in (
            db.query(PriceBar)
            .filter(PriceBar.ticker.in_(batch_tickers))
            .order_by(PriceBar.bar_date.asc())
            .all()
        ):
            bars_map[bar.ticker].append(bar)

        funds_map = {
            f.ticker: f for f in
            db.query(FundamentalData).filter(FundamentalData.ticker.in_(batch_tickers)).all()
        }
        snaps_map = {
            s.ticker: s for s in
            db.query(SMASnapshot).filter(SMASnapshot.ticker.in_(batch_tickers)).all()
        }

        for ticker in batch_tickers:
            bars = bars_map.get(ticker, [])
            if len(bars) < 200:
                continue
            stock = stocks_map.get(ticker)
            if not stock:
                continue

            df = build_ohlcv_df(bars)
            if df.empty:
                continue

            tech = compute_trend_score(df["close"])

            snap = snaps_map.get(ticker)
            if snap is None:
                snap = SMASnapshot(ticker=ticker)
                db.add(snap)
                snaps_map[ticker] = snap
            snap.sma50_current  = tech["sma50"]
            snap.sma200_current = tech["sma200"]
            snap.sma50_slope_63d = tech["sma50_slope_63d"]
            snap.is_trending_up = tech["is_trending_up"]
            snap.golden_cross   = tech["golden_cross"]
            snap.trend_score    = tech["trend_score"]

            fund = funds_map.get(ticker)
            if fund is None:
                val_score, overvalued = 0.5, False
            else:
                sector_pe, sector_ps = _get_sector_medians(stock.sector, db)
                val_score, overvalued = compute_valuation_score(fund.pe_ttm, fund.ps_ttm, sector_pe, sector_ps)

            has_earnings = ticker in upcoming_tickers
            composite = compute_composite_score(tech["trend_score"], val_score, overvalued, has_earnings)

            rec = db.query(RecommendationScore).filter_by(ticker=ticker).first()
            if rec is None:
                rec = RecommendationScore(ticker=ticker)
                db.add(rec)
            rec.trend_score     = tech["trend_score"]
            rec.valuation_score = val_score
            rec.composite_score = composite
            rec.is_overvalued   = overvalued
            rec.recommendation  = score_label(composite)
            rec.has_upcoming_earnings = has_earnings
            scored += 1

        db.commit()  # commit each batch — keeps memory tidy

    return scored
