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


def compute_trend_score(closes: pd.Series) -> dict:
    """
    Returns a dict with:
      - sma50: current SMA50
      - sma200: current SMA200
      - golden_cross: bool
      - is_trending_up: bool (SMA50 slope positive over ~3 months)
      - sma50_slope_63d: slope value
      - trend_score: 0.0–1.0
    """
    sma50 = compute_sma(closes, 50)
    sma200 = compute_sma(closes, 200)

    current_sma50 = float(sma50.iloc[-1]) if not sma50.empty and not pd.isna(sma50.iloc[-1]) else 0.0
    current_sma200 = float(sma200.iloc[-1]) if not sma200.empty and not pd.isna(sma200.iloc[-1]) else 0.0

    golden_cross = current_sma50 > current_sma200 > 0

    # Slope of SMA50 over last 63 trading days (~3 months)
    recent_sma50 = sma50.dropna().tail(63)
    slope = compute_slope(recent_sma50)
    is_trending_up = slope > 0.0003  # at least 0.03% per day positive drift

    golden_component = 1.0 if golden_cross else 0.0
    slope_normalized = max(0.0, min(1.0, (slope + 0.0015) / 0.003))
    trend_score = 0.5 * golden_component + 0.5 * slope_normalized

    return {
        "sma50": current_sma50,
        "sma200": current_sma200,
        "golden_cross": golden_cross,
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
