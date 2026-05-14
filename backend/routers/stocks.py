from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

import pandas as pd

from backend.database import get_db
from backend.models.stock import Stock, PriceBar
from backend.models.fundamentals import FundamentalData
from backend.schemas.stock import StockSchema, ChartResponse, PriceBarSchema, SMAPoint, FundamentalSchema
from backend.services.indicators import compute_sma, build_ohlcv_df

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/{ticker}", response_model=StockSchema)
def get_stock(ticker: str, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter_by(ticker=ticker.upper()).first()
    if not stock:
        raise HTTPException(status_code=404, detail="Stock not found")
    return stock


@router.get("/{ticker}/chart", response_model=ChartResponse)
def get_chart(
    ticker: str,
    resolution: str = Query(default="D", pattern="^(D|W|M)$"),
    db: Session = Depends(get_db),
):
    ticker = ticker.upper()
    bars = (
        db.query(PriceBar)
        .filter_by(ticker=ticker)
        .order_by(PriceBar.bar_date.asc())
        .all()
    )
    if not bars:
        raise HTTPException(status_code=404, detail="No price data")

    df = build_ohlcv_df(bars)
    closes = df["close"]

    sma50_series = compute_sma(closes, 50)
    sma200_series = compute_sma(closes, 200)

    ohlcv = [PriceBarSchema(
        bar_date=b.bar_date, open=b.open, high=b.high, low=b.low, close=b.close, volume=b.volume
    ) for b in bars]

    sma50 = [
        SMAPoint(date=df.iloc[i]["date"].date(), value=float(v))
        for i, v in enumerate(sma50_series) if not pd.isna(v)
    ]
    sma200 = [
        SMAPoint(date=df.iloc[i]["date"].date(), value=float(v))
        for i, v in enumerate(sma200_series) if not pd.isna(v)
    ]

    return ChartResponse(ticker=ticker, ohlcv=ohlcv, sma50=sma50, sma200=sma200)


@router.get("/{ticker}/fundamentals", response_model=FundamentalSchema)
def get_fundamentals(ticker: str, db: Session = Depends(get_db)):
    fund = db.query(FundamentalData).filter_by(ticker=ticker.upper()).first()
    if not fund:
        raise HTTPException(status_code=404, detail="No fundamental data")
    return fund
