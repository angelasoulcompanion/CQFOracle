"""
Price Repository
Data access layer for historical prices
"""

from datetime import date, timedelta
from decimal import Decimal
from typing import List, Optional, Tuple
from uuid import UUID

import numpy as np

from .base import BaseRepository


class PriceRepository(BaseRepository):
    """Repository for price data operations"""

    @property
    def table_name(self) -> str:
        return "historical_prices"

    @property
    def id_column(self) -> str:
        return "price_id"

    async def get_prices(
        self,
        asset_id: UUID,
        start_date: date = None,
        end_date: date = None,
        limit: int = 365
    ) -> List[dict]:
        """
        Get historical prices for an asset

        Args:
            asset_id: Asset UUID
            start_date: Start date (defaults to limit days ago)
            end_date: End date (defaults to today)
            limit: Maximum records

        Returns:
            List of price records ordered by date ASC
        """
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=limit)

        rows = await self.db.fetch(
            """
            SELECT date, open_price, high_price, low_price, close_price,
                   adj_close, volume, dividends, stock_splits
            FROM historical_prices
            WHERE asset_id = $1 AND date BETWEEN $2 AND $3
            ORDER BY date ASC
            LIMIT $4
            """,
            asset_id, start_date, end_date, limit
        )
        return [dict(row) for row in rows]

    async def get_latest_price(self, asset_id: UUID) -> Optional[dict]:
        """Get most recent price for an asset"""
        row = await self.db.fetchrow(
            """
            SELECT * FROM historical_prices
            WHERE asset_id = $1
            ORDER BY date DESC
            LIMIT 1
            """,
            asset_id
        )
        return dict(row) if row else None

    async def get_close_prices(
        self,
        asset_id: UUID,
        start_date: date = None,
        end_date: date = None,
        use_adj_close: bool = True
    ) -> List[Tuple[date, float]]:
        """
        Get close prices as list of (date, price) tuples

        Args:
            asset_id: Asset UUID
            start_date: Start date
            end_date: End date
            use_adj_close: Use adjusted close if available

        Returns:
            List of (date, close_price) tuples
        """
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365)

        price_col = "COALESCE(adj_close, close_price)" if use_adj_close else "close_price"

        rows = await self.db.fetch(
            f"""
            SELECT date, {price_col} as close
            FROM historical_prices
            WHERE asset_id = $1 AND date BETWEEN $2 AND $3
            ORDER BY date ASC
            """,
            asset_id, start_date, end_date
        )
        return [(row["date"], float(row["close"])) for row in rows]

    async def get_returns(
        self,
        asset_id: UUID,
        start_date: date = None,
        end_date: date = None,
        use_adj_close: bool = True
    ) -> np.ndarray:
        """
        Calculate daily returns for an asset

        Args:
            asset_id: Asset UUID
            start_date: Start date
            end_date: End date
            use_adj_close: Use adjusted close prices

        Returns:
            numpy array of daily returns
        """
        prices = await self.get_close_prices(
            asset_id, start_date, end_date, use_adj_close
        )

        if len(prices) < 2:
            return np.array([])

        price_array = np.array([p[1] for p in prices])
        returns = np.diff(price_array) / price_array[:-1]
        return returns

    async def get_multi_asset_prices(
        self,
        asset_ids: List[UUID],
        start_date: date = None,
        end_date: date = None
    ) -> dict:
        """
        Get close prices for multiple assets

        Args:
            asset_ids: List of asset UUIDs
            start_date: Start date
            end_date: End date

        Returns:
            Dict of asset_id -> list of (date, price) tuples
        """
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365)

        rows = await self.db.fetch(
            """
            SELECT asset_id, date, COALESCE(adj_close, close_price) as close
            FROM historical_prices
            WHERE asset_id = ANY($1) AND date BETWEEN $2 AND $3
            ORDER BY asset_id, date ASC
            """,
            asset_ids, start_date, end_date
        )

        result = {aid: [] for aid in asset_ids}
        for row in rows:
            result[row["asset_id"]].append((row["date"], float(row["close"])))

        return result

    async def upsert_price(
        self,
        asset_id: UUID,
        price_date: date,
        open_price: Decimal,
        high_price: Decimal,
        low_price: Decimal,
        close_price: Decimal,
        volume: int,
        adj_close: Decimal = None,
        dividends: Decimal = 0,
        stock_splits: Decimal = 1,
        source: str = "yahoo_finance"
    ) -> dict:
        """Insert or update a price record"""
        row = await self.db.fetchrow(
            """
            INSERT INTO historical_prices
            (asset_id, date, open_price, high_price, low_price, close_price,
             adj_close, volume, dividends, stock_splits, source)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            ON CONFLICT (asset_id, date) DO UPDATE SET
                open_price = EXCLUDED.open_price,
                high_price = EXCLUDED.high_price,
                low_price = EXCLUDED.low_price,
                close_price = EXCLUDED.close_price,
                adj_close = EXCLUDED.adj_close,
                volume = EXCLUDED.volume,
                dividends = EXCLUDED.dividends,
                stock_splits = EXCLUDED.stock_splits,
                fetched_at = NOW()
            RETURNING *
            """,
            asset_id, price_date, open_price, high_price, low_price,
            close_price, adj_close or close_price, volume, dividends,
            stock_splits, source
        )
        return dict(row)

    async def bulk_insert_prices(
        self,
        asset_id: UUID,
        prices: List[dict],
        source: str = "yahoo_finance"
    ) -> int:
        """
        Bulk insert price records

        Args:
            asset_id: Asset UUID
            prices: List of price dicts with keys: date, open, high, low, close, volume
            source: Data source

        Returns:
            Number of records inserted
        """
        records = [
            (
                asset_id,
                p["date"],
                p.get("open"),
                p.get("high"),
                p.get("low"),
                p["close"],
                p.get("adj_close", p["close"]),
                p.get("volume", 0),
                p.get("dividends", 0),
                p.get("stock_splits", 1),
                source
            )
            for p in prices
        ]

        # Use executemany with ON CONFLICT
        for record in records:
            await self.db.execute(
                """
                INSERT INTO historical_prices
                (asset_id, date, open_price, high_price, low_price, close_price,
                 adj_close, volume, dividends, stock_splits, source)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                ON CONFLICT (asset_id, date) DO UPDATE SET
                    close_price = EXCLUDED.close_price,
                    adj_close = EXCLUDED.adj_close,
                    volume = EXCLUDED.volume,
                    fetched_at = NOW()
                """,
                *record
            )

        return len(records)

    async def get_date_range(self, asset_id: UUID) -> Optional[Tuple[date, date]]:
        """Get available date range for an asset"""
        row = await self.db.fetchrow(
            """
            SELECT MIN(date) as min_date, MAX(date) as max_date
            FROM historical_prices
            WHERE asset_id = $1
            """,
            asset_id
        )
        if row and row["min_date"]:
            return (row["min_date"], row["max_date"])
        return None

    async def delete_prices(
        self,
        asset_id: UUID,
        start_date: date = None,
        end_date: date = None
    ) -> int:
        """Delete price records for an asset"""
        if start_date and end_date:
            result = await self.db.execute(
                "DELETE FROM historical_prices WHERE asset_id = $1 AND date BETWEEN $2 AND $3",
                asset_id, start_date, end_date
            )
        else:
            result = await self.db.execute(
                "DELETE FROM historical_prices WHERE asset_id = $1",
                asset_id
            )
        # Extract count from "DELETE N"
        return int(result.split()[-1]) if result else 0
