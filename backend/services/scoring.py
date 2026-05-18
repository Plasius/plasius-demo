from datetime import date, timedelta

from sqlalchemy.orm import Session
from sqlalchemy import func as sqlfunc

from backend.models.stock import Stock, SMASnapshot, PriceBar
from backend.models.fundamentals import FundamentalData, SectorMedian
from backend.models.scores import RecommendationScore
from backend.models.events import EarningsEvent
from backend.models.news import NewsItem
from backend.models.filings import FilingSummary
from backend.services.indicators import compute_trend_score, build_ohlcv_df

# Default sector medians if DB has none yet
FALLBACK_SECTOR_PE = 22.0
FALLBACK_SECTOR_PS = 3.5

# Revenue trend → filing score mapping
REVENUE_TREND_SCORES = {
    "accelerating": 0.90,
    "stable":       0.60,
    "decelerating": 0.30,
    "declining":    0.10,
}


def _get_sector_medians(sector: str, db: Session) -> tuple[float, float]:
    row = db.query(SectorMedian).filter_by(sector=sector).first()
    if row:
        return (row.median_pe or FALLBACK_SECTOR_PE), (row.median_ps or FALLBACK_SECTOR_PS)
    return FALLBACK_SECTOR_PE, FALLBACK_SECTOR_PS


def compute_valuation_score(
    pe_ttm: float,
    ps_ttm: float,
    sector_pe: float,
    sector_ps: float,
) -> tuple[float, bool, bool]:
    """
    Returns (valuation_score 0–1, is_overvalued bool, has_fundamentals bool).

    Stocks with NO P/E and NO P/S get score 0.0 and are capped at 0.54 composite
    so they can never reach Strong Buy — we can't recommend without any valuation.
    """
    ref_pe = sector_pe if sector_pe > 0 else FALLBACK_SECTOR_PE
    ref_ps = sector_ps if sector_ps > 0 else FALLBACK_SECTOR_PS

    has_pe = pe_ttm and pe_ttm > 0
    has_ps = ps_ttm and ps_ttm > 0
    has_fundamentals = has_pe or has_ps

    if not has_fundamentals:
        # No valuation data yet (pre-profit or not fetched) — give a slight uncertainty
        # discount rather than zeroing out. Trend + news can still earn Buy tier.
        # Strong Buy requires real valuation data (enforced via cap in compute_composite_score).
        return 0.4, False, False

    if has_pe:
        pe_score = max(0.0, min(1.0, 1.0 - pe_ttm / (2.0 * ref_pe)))
    else:
        # Negative/missing P/E (growth stage) — neutral, not punished hard
        pe_score = 0.35

    if has_ps:
        ps_score = max(0.0, min(1.0, 1.0 - ps_ttm / (2.0 * ref_ps)))
    else:
        ps_score = 0.35

    valuation_score = 0.6 * pe_score + 0.4 * ps_score

    is_overvalued = (
        (has_pe and pe_ttm > 2.0 * ref_pe) or
        (has_ps and ps_ttm > 3.0 * ref_ps)
    )

    return round(valuation_score, 4), is_overvalued, True


def _news_score(ticker: str, db: Session) -> float:
    """
    Average sentiment of the last 3 news items, normalised to 0–1.
    sentiment_score is in range [-1, +1] from MarketAux.
    Returns 0.5 (neutral) if no news found.
    """
    items = (
        db.query(NewsItem.sentiment_score)
        .filter(NewsItem.ticker == ticker)
        .order_by(NewsItem.published_at.desc())
        .limit(3)
        .all()
    )
    if not items:
        return 0.5
    avg = sum(r[0] for r in items) / len(items)
    # Convert -1..+1 → 0..1
    return round(max(0.0, min(1.0, (avg + 1.0) / 2.0)), 4)


def _filing_score(ticker: str, db: Session) -> float:
    """
    Score based on revenue_trend in the most recent FilingSummary.
    Returns 0.5 (neutral) if no Gemini summary exists yet.
    """
    row = (
        db.query(FilingSummary.revenue_trend)
        .filter(FilingSummary.ticker == ticker)
        .order_by(FilingSummary.generated_at.desc())
        .first()
    )
    if not row or not row[0]:
        return 0.5
    return REVENUE_TREND_SCORES.get(row[0].lower().strip(), 0.5)


def compute_composite_score(
    trend_score: float,
    valuation_score: float,
    news_score: float,
    filing_score: float,
    is_overvalued: bool,
    has_fundamentals: bool,
    has_upcoming_earnings: bool,
) -> float:
    """
    Composite = 0.35×trend + 0.25×valuation + 0.25×news + 0.15×filing

    Hard rules:
      - No fundamentals (pe=0 AND ps=0): cap at 0.54 (can't be Strong Buy)
      - Overvalued (>2× sector P/E or >3× sector P/S): cap at 0.45
      - Earnings within 14 days: +0.05 catalyst bonus
    """
    score = (
        0.35 * trend_score
        + 0.25 * valuation_score
        + 0.25 * news_score
        + 0.15 * filing_score
    )

    if has_upcoming_earnings:
        score = min(1.0, score + 0.05)

    if not has_fundamentals:
        # Can reach Buy but not Strong Buy without valuation data
        score = min(score, 0.64)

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

    Processes in batches of 50 to avoid loading all price bars into RAM at once.
    On a t4g.small (1.8 GB) with 500K+ price bars, loading everything at once
    causes OOM; batching keeps peak usage well under 400 MB.

    Composite formula (4 factors):
      0.35 × trend_score  (slope + cross recency)
      0.25 × valuation_score  (P/E + P/S vs sector medians)
      0.25 × news_score  (avg sentiment of last 3 news items)
      0.15 × filing_score  (revenue trend from Gemini SEC summary)
    """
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
            snap.sma50_current     = tech["sma50"]
            snap.sma200_current    = tech["sma200"]
            snap.sma50_slope_63d   = tech["sma50_slope_63d"]
            snap.is_trending_up    = tech["is_trending_up"]
            snap.golden_cross      = tech["golden_cross"]
            snap.golden_cross_days = tech["golden_cross_days"]
            snap.trend_score       = tech["trend_score"]

            fund = funds_map.get(ticker)
            if fund is None:
                val_score, overvalued, has_fund = 0.0, False, False
            else:
                sector_pe, sector_ps = _get_sector_medians(stock.sector, db)
                val_score, overvalued, has_fund = compute_valuation_score(
                    fund.pe_ttm, fund.ps_ttm, sector_pe, sector_ps
                )

            ns = _news_score(ticker, db)
            fs = _filing_score(ticker, db)

            has_earnings = ticker in upcoming_tickers
            composite = compute_composite_score(
                tech["trend_score"], val_score, ns, fs,
                overvalued, has_fund, has_earnings,
            )

            rec = db.query(RecommendationScore).filter_by(ticker=ticker).first()
            if rec is None:
                rec = RecommendationScore(ticker=ticker)
                db.add(rec)
            rec.current_price     = float(bars[-1].close) if bars else 0.0
            rec.trend_score       = tech["trend_score"]
            rec.valuation_score   = val_score
            rec.news_score        = ns
            rec.filing_score      = fs
            rec.composite_score   = composite
            rec.is_overvalued     = overvalued
            rec.recommendation    = score_label(composite)
            rec.has_upcoming_earnings = has_earnings
            scored += 1

        db.commit()  # commit each batch — keeps memory tidy

    return scored
