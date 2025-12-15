"""
Transaction Entity
Buy/Sell transaction history
"""

from datetime import datetime, date
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class TransactionType(str, Enum):
    """Transaction types"""
    BUY = "buy"
    SELL = "sell"
    DIVIDEND = "dividend"
    SPLIT = "split"
    TRANSFER_IN = "transfer_in"
    TRANSFER_OUT = "transfer_out"
    FEE = "fee"
    INTEREST = "interest"


class TransactionBase(BaseModel):
    """Base transaction fields"""
    portfolio_id: UUID
    asset_id: UUID
    transaction_type: TransactionType
    quantity: float = Field(..., description="Number of shares/units")
    price: float = Field(..., ge=0, description="Price per share")
    fees: float = Field(0, ge=0, description="Transaction fees")
    taxes: float = Field(0, ge=0, description="Taxes")
    transaction_date: date
    notes: Optional[str] = None


class TransactionCreate(TransactionBase):
    """Schema for creating a transaction"""
    settlement_date: Optional[date] = None

    @property
    def total_amount(self) -> float:
        """Calculate total transaction amount"""
        base = self.quantity * self.price
        if self.transaction_type in [TransactionType.BUY, TransactionType.TRANSFER_IN]:
            return base + self.fees + self.taxes
        else:
            return base - self.fees - self.taxes


class Transaction(TransactionBase):
    """Complete transaction entity"""
    transaction_id: UUID
    total_amount: float
    settlement_date: Optional[date] = None
    created_at: datetime

    # Joined fields
    symbol: Optional[str] = None
    asset_name: Optional[str] = None

    class Config:
        from_attributes = True


class TransactionSummary(BaseModel):
    """Transaction summary for a portfolio"""
    portfolio_id: UUID
    total_buys: float = 0
    total_sells: float = 0
    total_dividends: float = 0
    total_fees: float = 0
    net_invested: float = 0
    transaction_count: int = 0
