"""
Asset Entity
Represents tradable assets (stocks, crypto, bonds, etc.)
"""

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field


class AssetType(str, Enum):
    """Asset classification"""
    THAI_STOCK = "thai_stock"
    US_STOCK = "us_stock"
    CRYPTO = "crypto"
    ETF = "etf"
    MUTUAL_FUND = "mutual_fund"
    BOND = "bond"
    COMMODITY = "commodity"
    FOREX = "forex"
    INDEX = "index"
    OTHER = "other"


class AssetBase(BaseModel):
    """Base asset fields"""
    symbol: str = Field(..., max_length=20, description="Trading symbol (e.g., PTT.BK, AAPL)")
    name: str = Field(..., max_length=255, description="Full asset name")
    asset_type: AssetType = Field(..., description="Asset classification")
    exchange: Optional[str] = Field(None, max_length=50, description="Exchange code")
    currency: str = Field("THB", max_length=10, description="Trading currency")
    sector: Optional[str] = Field(None, max_length=100, description="Industry sector")
    industry: Optional[str] = Field(None, max_length=100, description="Specific industry")
    country: str = Field("Thailand", max_length=50, description="Country of origin")


class AssetCreate(AssetBase):
    """Schema for creating a new asset"""
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AssetUpdate(BaseModel):
    """Schema for updating an asset"""
    symbol: Optional[str] = Field(None, max_length=20)
    name: Optional[str] = Field(None, max_length=255)
    asset_type: Optional[AssetType] = None
    exchange: Optional[str] = Field(None, max_length=50)
    currency: Optional[str] = Field(None, max_length=10)
    sector: Optional[str] = Field(None, max_length=100)
    industry: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None
    metadata: Optional[Dict[str, Any]] = None


class Asset(AssetBase):
    """Complete asset entity"""
    asset_id: UUID
    is_active: bool = True
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AssetWithPrice(Asset):
    """Asset with latest price information"""
    latest_price: Optional[float] = None
    price_date: Optional[datetime] = None
    price_change: Optional[float] = None
    price_change_percent: Optional[float] = None
