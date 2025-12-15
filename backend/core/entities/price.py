"""
Price Entity
Historical price data for assets
"""

from datetime import datetime, date
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field


class PriceData(BaseModel):
    """Single price data point"""
    date: date
    open_price: Optional[float] = None
    high_price: Optional[float] = None
    low_price: Optional[float] = None
    close_price: float
    adj_close: Optional[float] = None
    volume: Optional[int] = None


class HistoricalPrice(PriceData):
    """Complete historical price record"""
    price_id: UUID
    asset_id: UUID
    dividends: float = 0
    stock_splits: float = 1
    source: str = "yahoo_finance"
    fetched_at: datetime

    class Config:
        from_attributes = True


class PriceDataCreate(BaseModel):
    """Schema for creating price data"""
    asset_id: UUID
    date: date
    open_price: Optional[float] = None
    high_price: Optional[float] = None
    low_price: Optional[float] = None
    close_price: float
    adj_close: Optional[float] = None
    volume: Optional[int] = None
    dividends: float = 0
    stock_splits: float = 1
    source: str = "yahoo_finance"


class PriceSeries(BaseModel):
    """Price series for an asset"""
    asset_id: UUID
    symbol: str
    prices: List[PriceData]
    start_date: date
    end_date: date
    count: int


class ReturnSeries(BaseModel):
    """Return series for an asset"""
    asset_id: UUID
    symbol: str
    returns: List[float]
    dates: List[date]
    return_type: str = "log"  # "log" or "simple"
    mean_return: float
    volatility: float
    annualized_return: float
    annualized_volatility: float
