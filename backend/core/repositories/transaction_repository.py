"""
Transaction Repository
Data access layer for transactions
"""

from datetime import date
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from .base import BaseRepository


class TransactionRepository(BaseRepository):
    """Repository for transaction operations"""

    @property
    def table_name(self) -> str:
        return "transactions"

    @property
    def id_column(self) -> str:
        return "transaction_id"

    async def get_by_portfolio(
        self,
        portfolio_id: UUID,
        limit: int = 100,
        offset: int = 0,
        transaction_type: str = None,
        start_date: date = None,
        end_date: date = None
    ) -> List[dict]:
        """
        Get transactions for a portfolio

        Args:
            portfolio_id: Portfolio UUID
            limit: Maximum records
            offset: Records to skip
            transaction_type: Filter by type
            start_date: Filter start date
            end_date: Filter end date

        Returns:
            List of transaction dicts with asset info
        """
        query = """
            SELECT t.*, a.symbol, a.name as asset_name
            FROM transactions t
            JOIN assets a ON t.asset_id = a.asset_id
            WHERE t.portfolio_id = $1
        """
        params = [portfolio_id]
        param_idx = 2

        if transaction_type:
            query += f" AND t.transaction_type = ${param_idx}"
            params.append(transaction_type)
            param_idx += 1

        if start_date:
            query += f" AND t.transaction_date >= ${param_idx}"
            params.append(start_date)
            param_idx += 1

        if end_date:
            query += f" AND t.transaction_date <= ${param_idx}"
            params.append(end_date)
            param_idx += 1

        query += f" ORDER BY t.transaction_date DESC, t.created_at DESC LIMIT ${param_idx} OFFSET ${param_idx + 1}"
        params.extend([limit, offset])

        rows = await self.db.fetch(query, *params)
        return [dict(row) for row in rows]

    async def get_by_asset(
        self,
        portfolio_id: UUID,
        asset_id: UUID
    ) -> List[dict]:
        """Get all transactions for a specific asset in portfolio"""
        rows = await self.db.fetch(
            """
            SELECT * FROM transactions
            WHERE portfolio_id = $1 AND asset_id = $2
            ORDER BY transaction_date DESC
            """,
            portfolio_id, asset_id
        )
        return [dict(row) for row in rows]

    async def create(
        self,
        portfolio_id: UUID,
        asset_id: UUID,
        transaction_type: str,
        quantity: Decimal,
        price: Decimal,
        transaction_date: date,
        fees: Decimal = 0,
        taxes: Decimal = 0,
        settlement_date: date = None,
        notes: str = None
    ) -> dict:
        """
        Create a new transaction

        Returns:
            Created transaction dict
        """
        # Calculate total amount
        base = quantity * price
        if transaction_type in ['buy', 'transfer_in']:
            total_amount = base + fees + taxes
        else:
            total_amount = base - fees - taxes

        row = await self.db.fetchrow(
            """
            INSERT INTO transactions
            (portfolio_id, asset_id, transaction_type, quantity, price,
             fees, taxes, total_amount, transaction_date, settlement_date, notes)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING *
            """,
            portfolio_id, asset_id, transaction_type, quantity, price,
            fees, taxes, total_amount, transaction_date, settlement_date, notes
        )
        return dict(row)

    async def get_total_invested(self, portfolio_id: UUID) -> Decimal:
        """Get total amount invested in portfolio"""
        result = await self.db.fetchval(
            """
            SELECT COALESCE(SUM(
                CASE
                    WHEN transaction_type IN ('buy', 'transfer_in') THEN total_amount
                    WHEN transaction_type IN ('sell', 'transfer_out') THEN -total_amount
                    ELSE 0
                END
            ), 0)
            FROM transactions
            WHERE portfolio_id = $1
            """,
            portfolio_id
        )
        return Decimal(str(result))

    async def get_cost_basis(
        self,
        portfolio_id: UUID,
        asset_id: UUID
    ) -> Optional[dict]:
        """
        Calculate cost basis for an asset in portfolio

        Returns:
            Dict with total_quantity, total_cost, average_cost
        """
        row = await self.db.fetchrow(
            """
            SELECT
                SUM(CASE
                    WHEN transaction_type IN ('buy', 'transfer_in') THEN quantity
                    WHEN transaction_type IN ('sell', 'transfer_out') THEN -quantity
                    ELSE 0
                END) as total_quantity,
                SUM(CASE
                    WHEN transaction_type IN ('buy', 'transfer_in') THEN total_amount
                    ELSE 0
                END) as total_cost,
                SUM(CASE
                    WHEN transaction_type IN ('buy', 'transfer_in') THEN quantity
                    ELSE 0
                END) as total_bought
            FROM transactions
            WHERE portfolio_id = $1 AND asset_id = $2
            """,
            portfolio_id, asset_id
        )

        if row and row["total_quantity"]:
            total_quantity = float(row["total_quantity"])
            total_cost = float(row["total_cost"])
            total_bought = float(row["total_bought"])

            return {
                "total_quantity": total_quantity,
                "total_cost": total_cost,
                "average_cost": total_cost / total_bought if total_bought > 0 else 0
            }
        return None

    async def get_realized_pnl(
        self,
        portfolio_id: UUID,
        start_date: date = None,
        end_date: date = None
    ) -> Decimal:
        """
        Calculate realized P&L from sells

        Note: This is a simplified calculation.
        For accurate P&L, use FIFO/LIFO accounting.
        """
        query = """
            SELECT COALESCE(SUM(
                CASE
                    WHEN transaction_type = 'sell' THEN total_amount
                    WHEN transaction_type = 'dividend' THEN total_amount
                    ELSE 0
                END
            ), 0) as realized
            FROM transactions
            WHERE portfolio_id = $1
        """
        params = [portfolio_id]
        param_idx = 2

        if start_date:
            query = query.replace("WHERE", f"WHERE transaction_date >= ${param_idx} AND")
            params.append(start_date)
            param_idx += 1

        if end_date:
            if "transaction_date" in query:
                query += f" AND transaction_date <= ${param_idx}"
            else:
                query = query.replace("WHERE", f"WHERE transaction_date <= ${param_idx} AND")
            params.append(end_date)

        result = await self.db.fetchval(query, *params)
        return Decimal(str(result))

    async def get_dividends(
        self,
        portfolio_id: UUID,
        start_date: date = None,
        end_date: date = None
    ) -> Decimal:
        """Get total dividends received"""
        query = """
            SELECT COALESCE(SUM(total_amount), 0)
            FROM transactions
            WHERE portfolio_id = $1 AND transaction_type = 'dividend'
        """
        params = [portfolio_id]

        if start_date:
            query += " AND transaction_date >= $2"
            params.append(start_date)

        if end_date:
            query += f" AND transaction_date <= ${len(params) + 1}"
            params.append(end_date)

        result = await self.db.fetchval(query, *params)
        return Decimal(str(result))

    async def get_summary(self, portfolio_id: UUID) -> dict:
        """
        Get transaction summary for portfolio

        Returns:
            Dict with counts and totals by type
        """
        rows = await self.db.fetch(
            """
            SELECT
                transaction_type,
                COUNT(*) as count,
                SUM(total_amount) as total
            FROM transactions
            WHERE portfolio_id = $1
            GROUP BY transaction_type
            """,
            portfolio_id
        )

        return {
            row["transaction_type"]: {
                "count": row["count"],
                "total": float(row["total"])
            }
            for row in rows
        }
