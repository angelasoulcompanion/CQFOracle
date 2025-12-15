"""
Portfolios API Routes
CRUD operations for portfolios and holdings
"""

from datetime import date
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query

from database import db
from core.entities.portfolio import (
    Portfolio, PortfolioCreate, PortfolioUpdate,
    PortfolioHolding, PortfolioHoldingCreate, PortfolioWithHoldings
)
from core.entities.transaction import Transaction, TransactionCreate, TransactionType

router = APIRouter()


# ========================================
# Portfolio CRUD
# ========================================

@router.get("", response_model=List[Portfolio])
async def list_portfolios(is_active: bool = True):
    """List all portfolios"""
    rows = await db.fetch(
        "SELECT * FROM portfolios WHERE is_active = $1 ORDER BY name",
        is_active
    )
    return [dict(row) for row in rows]


@router.get("/{portfolio_id}", response_model=PortfolioWithHoldings)
async def get_portfolio(portfolio_id: UUID):
    """Get portfolio with holdings"""
    # Get portfolio
    portfolio = await db.fetchrow(
        "SELECT * FROM portfolios WHERE portfolio_id = $1",
        portfolio_id
    )
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    # Get holdings with asset info
    holdings = await db.fetch(
        """
        SELECT h.*, a.symbol, a.name as asset_name, a.asset_type
        FROM portfolio_holdings h
        JOIN assets a ON h.asset_id = a.asset_id
        WHERE h.portfolio_id = $1
        ORDER BY h.weight DESC
        """,
        portfolio_id
    )

    portfolio_dict = dict(portfolio)
    portfolio_dict["holdings"] = [dict(h) for h in holdings]
    portfolio_dict["num_holdings"] = len(holdings)

    # Calculate total value if we have market values
    total_value = sum(h["market_value"] or 0 for h in holdings)
    portfolio_dict["total_value"] = total_value if total_value > 0 else None

    return portfolio_dict


@router.post("", response_model=Portfolio)
async def create_portfolio(portfolio: PortfolioCreate):
    """Create a new portfolio"""
    row = await db.fetchrow(
        """
        INSERT INTO portfolios (name, description, base_currency, benchmark_symbol, risk_free_rate, initial_capital, inception_date)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        RETURNING *
        """,
        portfolio.name, portfolio.description, portfolio.base_currency,
        portfolio.benchmark_symbol, portfolio.risk_free_rate,
        portfolio.initial_capital, portfolio.inception_date
    )
    return dict(row)


@router.put("/{portfolio_id}", response_model=Portfolio)
async def update_portfolio(portfolio_id: UUID, portfolio: PortfolioUpdate):
    """Update a portfolio"""
    updates = []
    params = []
    param_idx = 1

    for field, value in portfolio.model_dump(exclude_unset=True).items():
        if value is not None:
            updates.append(f"{field} = ${param_idx}")
            params.append(value)
            param_idx += 1

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    params.append(portfolio_id)
    query = f"""
        UPDATE portfolios SET {', '.join(updates)}, updated_at = NOW()
        WHERE portfolio_id = ${param_idx}
        RETURNING *
    """

    row = await db.fetchrow(query, *params)
    if not row:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return dict(row)


@router.delete("/{portfolio_id}")
async def delete_portfolio(portfolio_id: UUID):
    """Soft delete a portfolio"""
    result = await db.execute(
        "UPDATE portfolios SET is_active = false WHERE portfolio_id = $1",
        portfolio_id
    )
    if result == "UPDATE 0":
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return {"message": "Portfolio deactivated"}


# ========================================
# Holdings
# ========================================

@router.get("/{portfolio_id}/holdings", response_model=List[PortfolioHolding])
async def get_holdings(portfolio_id: UUID):
    """Get all holdings for a portfolio"""
    rows = await db.fetch(
        """
        SELECT h.*, a.symbol, a.name as asset_name, a.asset_type
        FROM portfolio_holdings h
        JOIN assets a ON h.asset_id = a.asset_id
        WHERE h.portfolio_id = $1
        ORDER BY h.weight DESC
        """,
        portfolio_id
    )
    return [dict(row) for row in rows]


@router.post("/{portfolio_id}/holdings", response_model=PortfolioHolding)
async def add_or_update_holding(portfolio_id: UUID, holding: PortfolioHoldingCreate):
    """Add or update a holding in a portfolio"""
    # Check portfolio exists
    portfolio = await db.fetchrow(
        "SELECT portfolio_id FROM portfolios WHERE portfolio_id = $1",
        portfolio_id
    )
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    # Check asset exists
    asset = await db.fetchrow(
        "SELECT asset_id FROM assets WHERE asset_id = $1",
        holding.asset_id
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    # Upsert holding
    row = await db.fetchrow(
        """
        INSERT INTO portfolio_holdings
        (portfolio_id, asset_id, weight, quantity, average_cost, target_weight, min_weight, max_weight)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        ON CONFLICT (portfolio_id, asset_id) DO UPDATE SET
            weight = EXCLUDED.weight,
            quantity = COALESCE(EXCLUDED.quantity, portfolio_holdings.quantity),
            average_cost = COALESCE(EXCLUDED.average_cost, portfolio_holdings.average_cost),
            target_weight = COALESCE(EXCLUDED.target_weight, portfolio_holdings.target_weight),
            min_weight = EXCLUDED.min_weight,
            max_weight = EXCLUDED.max_weight,
            updated_at = NOW()
        RETURNING *
        """,
        portfolio_id, holding.asset_id, holding.weight, holding.quantity,
        holding.average_cost, holding.target_weight, holding.min_weight, holding.max_weight
    )
    return dict(row)


@router.put("/{portfolio_id}/holdings/{asset_id}", response_model=PortfolioHolding)
async def update_holding(portfolio_id: UUID, asset_id: UUID, data: dict):
    """Update a single holding (weight, quantity, average_cost)"""
    # Build dynamic update
    updates = []
    params = []
    param_idx = 1

    allowed_fields = ["weight", "quantity", "average_cost", "target_weight", "min_weight", "max_weight"]
    for field in allowed_fields:
        if field in data and data[field] is not None:
            updates.append(f"{field} = ${param_idx}")
            params.append(data[field])
            param_idx += 1

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    params.extend([portfolio_id, asset_id])
    query = f"""
        UPDATE portfolio_holdings
        SET {', '.join(updates)}, updated_at = NOW()
        WHERE portfolio_id = ${param_idx} AND asset_id = ${param_idx + 1}
        RETURNING *
    """

    row = await db.fetchrow(query, *params)
    if not row:
        raise HTTPException(status_code=404, detail="Holding not found")

    # Get asset info
    asset = await db.fetchrow(
        "SELECT symbol, name as asset_name, asset_type FROM assets WHERE asset_id = $1",
        asset_id
    )
    result = dict(row)
    if asset:
        result.update(dict(asset))

    return result


@router.delete("/{portfolio_id}/holdings/{asset_id}")
async def remove_holding(portfolio_id: UUID, asset_id: UUID):
    """Remove a holding from a portfolio"""
    result = await db.execute(
        "DELETE FROM portfolio_holdings WHERE portfolio_id = $1 AND asset_id = $2",
        portfolio_id, asset_id
    )
    if result == "DELETE 0":
        raise HTTPException(status_code=404, detail="Holding not found")
    return {"message": "Holding removed"}


@router.put("/{portfolio_id}/holdings/rebalance")
async def rebalance_weights(portfolio_id: UUID, weights: dict):
    """
    Rebalance portfolio weights

    Args:
        weights: Dict of {asset_id: new_weight}
    """
    # Validate weights sum to ~1
    total_weight = sum(weights.values())
    if abs(total_weight - 1.0) > 0.001:
        raise HTTPException(
            status_code=400,
            detail=f"Weights must sum to 1.0 (got {total_weight})"
        )

    # Update each weight
    async with db.transaction() as conn:
        for asset_id, weight in weights.items():
            await conn.execute(
                """
                UPDATE portfolio_holdings
                SET weight = $1, updated_at = NOW()
                WHERE portfolio_id = $2 AND asset_id = $3
                """,
                weight, portfolio_id, UUID(asset_id)
            )

    return {"message": "Portfolio rebalanced", "weights": weights}


# ========================================
# Transactions
# ========================================

@router.get("/{portfolio_id}/transactions", response_model=List[Transaction])
async def get_transactions(
    portfolio_id: UUID,
    limit: int = Query(100, le=1000),
    offset: int = 0
):
    """Get transactions for a portfolio"""
    rows = await db.fetch(
        """
        SELECT t.*, a.symbol, a.name as asset_name
        FROM transactions t
        JOIN assets a ON t.asset_id = a.asset_id
        WHERE t.portfolio_id = $1
        ORDER BY t.transaction_date DESC, t.created_at DESC
        LIMIT $2 OFFSET $3
        """,
        portfolio_id, limit, offset
    )
    return [dict(row) for row in rows]


@router.post("/{portfolio_id}/transactions", response_model=Transaction)
async def create_transaction(portfolio_id: UUID, transaction: TransactionCreate):
    """Record a new transaction"""
    # Calculate total amount
    base = transaction.quantity * transaction.price
    if transaction.transaction_type in [TransactionType.BUY, TransactionType.TRANSFER_IN]:
        total_amount = base + transaction.fees + transaction.taxes
    else:
        total_amount = base - transaction.fees - transaction.taxes

    row = await db.fetchrow(
        """
        INSERT INTO transactions
        (portfolio_id, asset_id, transaction_type, quantity, price, fees, taxes, total_amount, transaction_date, settlement_date, notes)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
        RETURNING *
        """,
        portfolio_id, transaction.asset_id, transaction.transaction_type.value,
        transaction.quantity, transaction.price, transaction.fees, transaction.taxes,
        total_amount, transaction.transaction_date, transaction.settlement_date, transaction.notes
    )
    return dict(row)
