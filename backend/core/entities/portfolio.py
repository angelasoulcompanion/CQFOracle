"""
Portfolio Entity
Represents investment portfolios and holdings
"""

from datetime import datetime, date
from typing import Optional, List, Dict, Any
from uuid import UUID
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


class PortfolioBase(BaseModel):
    """Base portfolio fields"""
    name: str = Field(..., max_length=100, description="Portfolio name")
    description: Optional[str] = Field(None, description="Portfolio description")
    base_currency: str = Field("THB", max_length=10, description="Base currency")
    benchmark_symbol: str = Field("^SET", max_length=20, description="Benchmark index")
    risk_free_rate: float = Field(0.02, ge=0, le=1, description="Risk-free rate (annual)")


class PortfolioCreate(PortfolioBase):
    """Schema for creating a new portfolio"""
    initial_capital: Optional[float] = Field(None, ge=0)
    inception_date: Optional[date] = None


class PortfolioUpdate(BaseModel):
    """Schema for updating a portfolio"""
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    base_currency: Optional[str] = Field(None, max_length=10)
    benchmark_symbol: Optional[str] = Field(None, max_length=20)
    risk_free_rate: Optional[float] = Field(None, ge=0, le=1)
    initial_capital: Optional[float] = Field(None, ge=0)
    is_active: Optional[bool] = None


class Portfolio(PortfolioBase):
    """Complete portfolio entity"""
    portfolio_id: UUID
    initial_capital: Optional[float] = None
    inception_date: Optional[date] = None
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PortfolioHoldingBase(BaseModel):
    """Base holding fields"""
    asset_id: UUID
    weight: float = Field(..., ge=0, le=1, description="Portfolio weight (0-1)")
    quantity: Optional[float] = Field(None, ge=0, description="Number of shares/units")
    average_cost: Optional[float] = Field(None, ge=0, description="Average cost basis")


class PortfolioHoldingCreate(PortfolioHoldingBase):
    """Schema for creating/updating a holding"""
    target_weight: Optional[float] = Field(None, ge=0, le=1)
    min_weight: float = Field(0.0, ge=0, le=1)
    max_weight: float = Field(1.0, ge=0, le=1)


class PortfolioHolding(PortfolioHoldingBase):
    """Complete holding entity"""
    holding_id: UUID
    portfolio_id: UUID
    market_value: Optional[float] = None
    target_weight: Optional[float] = None
    min_weight: float = 0.0
    max_weight: float = 1.0
    created_at: datetime
    updated_at: datetime

    # Joined fields (from assets table)
    symbol: Optional[str] = None
    asset_name: Optional[str] = None
    asset_type: Optional[str] = None

    class Config:
        from_attributes = True


class PortfolioWithHoldings(Portfolio):
    """Portfolio with its holdings"""
    holdings: List[PortfolioHolding] = []
    total_value: Optional[float] = None
    num_holdings: int = 0


class PortfolioSummary(BaseModel):
    """Portfolio summary with key metrics"""
    portfolio_id: UUID
    name: str
    total_value: Optional[float] = None
    total_return: Optional[float] = None
    sharpe_ratio: Optional[float] = None
    volatility: Optional[float] = None
    num_holdings: int = 0
    last_updated: Optional[datetime] = None
