from datetime import date, datetime
from pydantic import BaseModel


class StockSchema(BaseModel):
    ticker: str
    name: str
    sector: str
    industry: str
    market_cap: float
    source: str
    in_watchlist: bool

    model_config = {"from_attributes": True}


class PriceBarSchema(BaseModel):
    bar_date: date
    open: float
    high: float
    low: float
    close: float
    volume: float

    model_config = {"from_attributes": True}


class SMAPoint(BaseModel):
    date: date
    value: float


class ChartResponse(BaseModel):
    ticker: str
    ohlcv: list[PriceBarSchema]
    sma50: list[SMAPoint]
    sma200: list[SMAPoint]


class FundamentalSchema(BaseModel):
    ticker: str
    pe_ttm: float
    ps_ttm: float
    pb_ttm: float
    revenue_growth_yoy: float
    gross_margin: float
    updated_at: datetime

    model_config = {"from_attributes": True}
