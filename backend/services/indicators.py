import pandas as pd


def compute_sma(closes: pd.Series, window: int) -> pd.Series:
    return closes.rolling(window=window, min_periods=window).mean()


def compute_slope(series: pd.Series) -> float:
    """Linear regression slope as % change per day using least squares."""
    s = series.dropna()
    if len(s) < 10:
        return 0.0

    y = s.values.astype(float)
    if y.mean() == 0:
        return 0.0

    x = list(range(len(s)))
    n = len(x)
    sum_x = sum(x)
    sum_y = sum(y)
    sum_xy = sum(xi * yi for xi, yi in zip(x, y))
    sum_x2 = sum(xi * xi for xi in x)

    denom = n * sum_x2 - sum_x * sum_x
    if denom == 0:
        return 0.0

    slope = (n * sum_xy - sum_x * sum_y) / denom
    return float(slope / y.mean())  # slope as fraction per day


def _days_since_golden_cross(sma50: pd.Series, sma200: pd.Series) -> int:
    """
    Find how many trading days ago SMA50 last crossed ABOVE SMA200.
    Returns -1 if no such cross exists in the available data (or SMA50 < SMA200 now).
    Returns 0 if cross was today.

    A cross is detected at index i when:
      sma50[i] > sma200[i]  AND  sma50[i-1] <= sma200[i-1]
    We search backwards from the most recent bar.
    """
    s50 = sma50.dropna()
    s200 = sma200.dropna()
    common = s50.index.intersection(s200.index)
    if len(common) < 2:
        return -1

    a = s50.loc[common].values
    b = s200.loc[common].values

    # Current state: must be in golden cross to matter
    if a[-1] <= b[-1]:
        return -1

    # Walk backwards to find the most recent crossover point
    for i in range(len(a) - 1, 0, -1):
        if a[i] > b[i] and a[i - 1] <= b[i - 1]:
            return len(a) - 1 - i  # trading days since cross

    # SMA50 has been above SMA200 for entire history — very old cross
    return len(a)  # older than all available data


def _cross_score(days: int) -> float:
    """
    Convert days-since-cross to a 0-1 score.
    Fresh crosses are the most exciting signal for emerging stocks.
    Old crosses (years ago) are less meaningful for discovery investing.
    """
    if days < 0:
        return 0.0        # no cross / currently below
    if days <= 90:
        return 1.0        # fresh cross — magnificent
    if days <= 252:
        return 0.65       # confirmed and holding (~6 months–1 year)
    if days <= 504:
        return 0.30       # older (1–2 years), still bullish but not a discovery signal
    return 0.10           # very old — has been in bull trend for 2+ years


def compute_trend_score(closes: pd.Series) -> dict:
    """
    Returns a dict with:
      - sma20, sma50, sma200: current values
      - golden_cross: bool (SMA20 > SMA50 > SMA200 right now)
      - golden_cross_days: int — trading days since SMA50 crossed above SMA200 (-1 = never/below)
      - is_trending_up: bool
      - sma50_slope_63d: slope value
      - trend_score: 0.0–1.0

    Formula:
      trend_score = 0.50 * slope_score + 0.50 * cross_score

    Golden cross recency drives half the trend score:
      < 90 days  → 1.0  (fresh, magnificent for discovery)
      < 252 days → 0.65 (confirmed, strong)
      < 504 days → 0.30 (old, still bullish)
      ≥ 504 days → 0.10 (very old, has been running for years)
      no cross   → 0.0

    Slope drives the other half — ensures momentum matters even
    when there's no cross yet (e.g. early-stage recovery).
    """
    sma20  = compute_sma(closes, 20)
    sma50  = compute_sma(closes, 50)
    sma200 = compute_sma(closes, 200)

    current_sma20  = float(sma20.iloc[-1])  if not sma20.empty  and not pd.isna(sma20.iloc[-1])  else 0.0
    current_sma50  = float(sma50.iloc[-1])  if not sma50.empty  and not pd.isna(sma50.iloc[-1])  else 0.0
    current_sma200 = float(sma200.iloc[-1]) if not sma200.empty and not pd.isna(sma200.iloc[-1]) else 0.0

    # Strict alignment: short > mid > long
    golden_cross = (current_sma20 > current_sma50 > current_sma200 > 0)

    # Days since SMA50 crossed above SMA200 (recency matters for discovery)
    days_since_cross = _days_since_golden_cross(sma50, sma200)
    cross_score = _cross_score(days_since_cross)

    # Slope of SMA50 over last 63 trading days (~3 months)
    recent_sma50 = sma50.dropna().tail(63)
    slope = compute_slope(recent_sma50)
    is_trending_up = slope > 0.0003  # at least 0.03%/day positive drift

    # Normalize slope: -0.2%/day → 0.0, +0.5%/day → 1.0
    slope_score = max(0.0, min(1.0, (slope + 0.002) / 0.007))

    # Equal weight: slope momentum + cross recency
    trend_score = 0.50 * slope_score + 0.50 * cross_score

    return {
        "sma20": current_sma20,
        "sma50": current_sma50,
        "sma200": current_sma200,
        "golden_cross": golden_cross,
        "golden_cross_days": days_since_cross,
        "is_trending_up": is_trending_up,
        "sma50_slope_63d": slope,
        "trend_score": round(trend_score, 4),
    }


def build_ohlcv_df(price_bars: list) -> pd.DataFrame:
    """Build a DataFrame from PriceBar ORM objects."""
    if not price_bars:
        return pd.DataFrame()
    rows = [{"date": b.bar_date, "close": b.close, "open": b.open, "high": b.high, "low": b.low, "volume": b.volume}
            for b in price_bars]
    df = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
    df["date"] = pd.to_datetime(df["date"])
    return df
