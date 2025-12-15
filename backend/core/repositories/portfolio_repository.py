"""
Portfolio Repository
Data access layer for portfolios and holdings
"""

from datetime import date
from decimal import Decimal
from typing import List, Optional, Dict
from uuid import UUID

from .base import BaseRepository


class PortfolioRepository(BaseRepository):
    """Repository for portfolio operations"""

    @property
    def table_name(self) -> str:
        return "portfolios"

    @property
    def id_column(self) -> str:
        return "portfolio_id"

    async def get_active(self) -> List[dict]:
        """Get all active portfolios"""
        rows = await self.db.fetch(
            "SELECT * FROM portfolios WHERE is_active = true ORDER BY name"
        )
        return [dict(row) for row in rows]

    async def get_with_holdings(self, portfolio_id: UUID) -> Optional[dict]:
        """
        Get portfolio with all holdings

        Args:
            portfolio_id: Portfolio UUID

        Returns:
            Portfolio dict with holdings list
        """
        # Get portfolio
        portfolio = await self.get_by_id(portfolio_id)
        if not portfolio:
            return None

        # Get holdings with asset info
        holdings = await self.db.fetch(
            """
            SELECT h.*, a.symbol, a.name as asset_name, a.asset_type, a.currency
            FROM portfolio_holdings h
            JOIN assets a ON h.asset_id = a.asset_id
            WHERE h.portfolio_id = $1
            ORDER BY h.weight DESC
            """,
            portfolio_id
        )

        portfolio["holdings"] = [dict(h) for h in holdings]
        portfolio["num_holdings"] = len(holdings)

        # Calculate total value
        total_value = sum(h["market_value"] or 0 for h in holdings)
        portfolio["total_value"] = total_value if total_value > 0 else None

        return portfolio

    async def create(
        self,
        name: str,
        description: str = None,
        base_currency: str = "THB",
        benchmark_symbol: str = "^SET",
        risk_free_rate: float = 0.02,
        initial_capital: Decimal = None,
        inception_date: date = None
    ) -> dict:
        """Create a new portfolio"""
        row = await self.db.fetchrow(
            """
            INSERT INTO portfolios (name, description, base_currency, benchmark_symbol,
                                   risk_free_rate, initial_capital, inception_date)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING *
            """,
            name, description, base_currency, benchmark_symbol,
            risk_free_rate, initial_capital, inception_date
        )
        return dict(row)

    async def update(self, portfolio_id: UUID, **kwargs) -> Optional[dict]:
        """Update portfolio"""
        if not kwargs:
            return await self.get_by_id(portfolio_id)

        updates = []
        params = []
        param_idx = 1

        for field, value in kwargs.items():
            updates.append(f"{field} = ${param_idx}")
            params.append(value)
            param_idx += 1

        params.append(portfolio_id)
        query = f"""
            UPDATE portfolios SET {', '.join(updates)}, updated_at = NOW()
            WHERE portfolio_id = ${param_idx}
            RETURNING *
        """

        row = await self.db.fetchrow(query, *params)
        return dict(row) if row else None

    # ========================================
    # Holdings Operations
    # ========================================

    async def get_holdings(self, portfolio_id: UUID) -> List[dict]:
        """Get all holdings for a portfolio"""
        rows = await self.db.fetch(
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

    async def get_holding(self, portfolio_id: UUID, asset_id: UUID) -> Optional[dict]:
        """Get specific holding"""
        row = await self.db.fetchrow(
            """
            SELECT h.*, a.symbol, a.name as asset_name
            FROM portfolio_holdings h
            JOIN assets a ON h.asset_id = a.asset_id
            WHERE h.portfolio_id = $1 AND h.asset_id = $2
            """,
            portfolio_id, asset_id
        )
        return dict(row) if row else None

    async def upsert_holding(
        self,
        portfolio_id: UUID,
        asset_id: UUID,
        weight: float,
        quantity: Decimal = None,
        average_cost: Decimal = None,
        market_value: Decimal = None,
        target_weight: float = None,
        min_weight: float = 0.0,
        max_weight: float = 1.0
    ) -> dict:
        """Add or update a holding"""
        row = await self.db.fetchrow(
            """
            INSERT INTO portfolio_holdings
            (portfolio_id, asset_id, weight, quantity, average_cost, market_value,
             target_weight, min_weight, max_weight)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            ON CONFLICT (portfolio_id, asset_id) DO UPDATE SET
                weight = EXCLUDED.weight,
                quantity = COALESCE(EXCLUDED.quantity, portfolio_holdings.quantity),
                average_cost = COALESCE(EXCLUDED.average_cost, portfolio_holdings.average_cost),
                market_value = COALESCE(EXCLUDED.market_value, portfolio_holdings.market_value),
                target_weight = COALESCE(EXCLUDED.target_weight, portfolio_holdings.target_weight),
                min_weight = EXCLUDED.min_weight,
                max_weight = EXCLUDED.max_weight,
                updated_at = NOW()
            RETURNING *
            """,
            portfolio_id, asset_id, weight, quantity, average_cost,
            market_value, target_weight, min_weight, max_weight
        )
        return dict(row)

    async def remove_holding(self, portfolio_id: UUID, asset_id: UUID) -> bool:
        """Remove a holding from portfolio"""
        result = await self.db.execute(
            "DELETE FROM portfolio_holdings WHERE portfolio_id = $1 AND asset_id = $2",
            portfolio_id, asset_id
        )
        return result != "DELETE 0"

    async def update_weights(self, portfolio_id: UUID, weights: Dict[UUID, float]) -> bool:
        """
        Update multiple holding weights at once

        Args:
            portfolio_id: Portfolio UUID
            weights: Dict of asset_id -> new_weight

        Returns:
            True if successful
        """
        async with self.db.transaction() as conn:
            for asset_id, weight in weights.items():
                await conn.execute(
                    """
                    UPDATE portfolio_holdings
                    SET weight = $1, updated_at = NOW()
                    WHERE portfolio_id = $2 AND asset_id = $3
                    """,
                    weight, portfolio_id, asset_id
                )
        return True

    async def get_weights(self, portfolio_id: UUID) -> Dict[UUID, float]:
        """
        Get current weights as a dictionary

        Returns:
            Dict of asset_id -> weight
        """
        rows = await self.db.fetch(
            "SELECT asset_id, weight FROM portfolio_holdings WHERE portfolio_id = $1",
            portfolio_id
        )
        return {row["asset_id"]: float(row["weight"]) for row in rows}

    async def get_asset_ids(self, portfolio_id: UUID) -> List[UUID]:
        """Get list of asset IDs in portfolio"""
        rows = await self.db.fetch(
            "SELECT asset_id FROM portfolio_holdings WHERE portfolio_id = $1",
            portfolio_id
        )
        return [row["asset_id"] for row in rows]
