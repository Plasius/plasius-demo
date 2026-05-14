import asyncio
import logging
from datetime import date, timedelta

import yfinance as yf
import pandas as pd

from backend.database import SessionLocal
from backend.models.stock import Stock, PriceBar

logger = logging.getLogger(__name__)
BATCH_SIZE = 50  # yfinance handles multi-ticker downloads efficiently


def _download_batch(tickers: list[str], period: str = "1y") -> dict[str, pd.DataFrame]:
    """Download OHLCV for a batch of tickers. Returns {ticker: df}."""
    try:
        raw = yf.download(
            tickers,
            period=period,
            interval="1d",
            progress=False,
            auto_adjust=True,
            threads=True,
        )
    except Exception as e:
        logger.warning(f"fetch_ohlcv: yfinance download failed: {e}")
        return {}

    if raw.empty:
        return {}

    result: dict[str, pd.DataFrame] = {}
    if len(tickers) == 1:
        # Single ticker — flat columns
        t = tickers[0]
        if not raw.empty:
            result[t] = raw
    else:
        # Multi-ticker — MultiIndex columns (field, ticker)
        for ticker in tickers:
            try:
                df = raw.xs(ticker, axis=1, level=1).dropna(how="all")
                if not df.empty:
                    result[ticker] = df
            except KeyError:
                pass
    return result


async def _save_batch(ticker_data: dict[str, pd.DataFrame], db) -> int:
    added = 0
    for ticker, df in ticker_data.items():
        existing_dates = {
            b.bar_date for b in db.query(PriceBar).filter_by(ticker=ticker).all()
        }
        for idx, row in df.iterrows():
            bar_date = idx.date() if hasattr(idx, "date") else idx
            if bar_date in existing_dates:
                continue
            try:
                db.add(PriceBar(
                    ticker=ticker,
                    bar_date=bar_date,
                    open=float(row.get("Open", 0) or 0),
                    high=float(row.get("High", 0) or 0),
                    low=float(row.get("Low", 0) or 0),
                    close=float(row.get("Close", 0) or 0),
                    volume=float(row.get("Volume", 0) or 0),
                ))
                added += 1
            except Exception:
                pass
        if added > 0:
            db.commit()
    return added


async def fetch_ohlcv_job() -> None:
    logger.info("fetch_ohlcv: starting")
    db = SessionLocal()
    try:
        all_stocks = db.query(Stock).filter_by(excluded=False).all()
        tickers = [s.ticker for s in all_stocks]
    finally:
        db.close()

    total_added = 0
    batches = [tickers[i:i + BATCH_SIZE] for i in range(0, len(tickers), BATCH_SIZE)]
    logger.info(f"fetch_ohlcv: {len(tickers)} tickers in {len(batches)} batches")

    for i, batch in enumerate(batches):
        try:
            ticker_data = await asyncio.get_event_loop().run_in_executor(
                None, lambda b=batch: _download_batch(b, period="2y")
            )
            db = SessionLocal()
            try:
                n = await _save_batch(ticker_data, db)
                total_added += n
            finally:
                db.close()
        except Exception as e:
            logger.warning(f"fetch_ohlcv: batch {i} failed: {e}")
        # Brief pause between batches to avoid hammering yfinance
        await asyncio.sleep(1)

    logger.info(f"fetch_ohlcv: done, {total_added} new bars added")

    # Trigger score computation after OHLCV is refreshed
    from backend.jobs.compute_scores import compute_scores_job
    await compute_scores_job()
