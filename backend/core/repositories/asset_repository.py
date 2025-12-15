"""
Asset Repository
Data access layer for assets table
"""

from typing import List, Optional
from uuid import UUID

from .base import BaseRepository


class AssetRepository(BaseRepository):
    """Repository for asset operations"""

    @property
    def table_name(self) -> str:
        return "assets"

    @property
    def id_column(self) -> str:
        return "asset_id"

    async def get_by_symbol(self, symbol: str, exchange: str = None) -> Optional[dict]:
        """
        Get asset by symbol

        Args:
            symbol: Asset symbol (e.g., 'AAPL', 'PTT.BK')
            exchange: Optional exchange filter

        Returns:
            Asset dict or None
        """
        if exchange:
            row = await self.db.fetchrow(
                "SELECT * FROM assets WHERE symbol = $1 AND exchange = $2",
                symbol, exchange
            )
        else:
            row = await self.db.fetchrow(
                "SELECT * FROM assets WHERE symbol = $1",
                symbol
            )
        return dict(row) if row else None

    async def get_active(
        self,
        asset_type: str = None,
        sector: str = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[dict]:
        """
        Get active assets with optional filters

        Args:
            asset_type: Filter by asset type
            sector: Filter by sector
            limit: Maximum records
            offset: Records to skip

        Returns:
            List of asset dicts
        """
        query = "SELECT * FROM assets WHERE is_active = true"
        params = []
        param_idx = 1

        if asset_type:
            query += f" AND asset_type = ${param_idx}"
            params.append(asset_type)
            param_idx += 1

        if sector:
            query += f" AND sector = ${param_idx}"
            params.append(sector)
            param_idx += 1

        query += f" ORDER BY symbol LIMIT ${param_idx} OFFSET ${param_idx + 1}"
        params.extend([limit, offset])

        rows = await self.db.fetch(query, *params)
        return [dict(row) for row in rows]

    async def search(self, query: str, limit: int = 20) -> List[dict]:
        """
        Search assets by symbol or name

        Args:
            query: Search string
            limit: Maximum results

        Returns:
            List of matching assets
        """
        rows = await self.db.fetch(
            """
            SELECT * FROM assets
            WHERE is_active = true
            AND (symbol ILIKE $1 OR name ILIKE $1)
            ORDER BY
                CASE WHEN symbol ILIKE $2 THEN 0 ELSE 1 END,
                symbol
            LIMIT $3
            """,
            f"%{query}%", f"{query}%", limit
        )
        return [dict(row) for row in rows]

    async def create(
        self,
        symbol: str,
        name: str,
        asset_type: str,
        exchange: str = None,
        currency: str = "THB",
        sector: str = None,
        industry: str = None,
        country: str = "Thailand",
        metadata: dict = None
    ) -> dict:
        """
        Create a new asset

        Returns:
            Created asset dict
        """
        row = await self.db.fetchrow(
            """
            INSERT INTO assets (symbol, name, asset_type, exchange, currency, sector, industry, country, metadata)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING *
            """,
            symbol, name, asset_type, exchange, currency,
            sector, industry, country, metadata or {}
        )
        return dict(row)

    async def update(self, asset_id: UUID, **kwargs) -> Optional[dict]:
        """
        Update an asset

        Args:
            asset_id: Asset UUID
            **kwargs: Fields to update

        Returns:
            Updated asset dict or None
        """
        if not kwargs:
            return await self.get_by_id(asset_id)

        updates = []
        params = []
        param_idx = 1

        for field, value in kwargs.items():
            updates.append(f"{field} = ${param_idx}")
            params.append(value)
            param_idx += 1

        params.append(asset_id)
        query = f"""
            UPDATE assets SET {', '.join(updates)}, updated_at = NOW()
            WHERE asset_id = ${param_idx}
            RETURNING *
        """

        row = await self.db.fetchrow(query, *params)
        return dict(row) if row else None

    async def get_by_type(self, asset_type: str) -> List[dict]:
        """Get all assets of a specific type"""
        rows = await self.db.fetch(
            "SELECT * FROM assets WHERE asset_type = $1 AND is_active = true ORDER BY symbol",
            asset_type
        )
        return [dict(row) for row in rows]

    async def get_sectors(self) -> List[str]:
        """Get list of unique sectors"""
        rows = await self.db.fetch(
            "SELECT DISTINCT sector FROM assets WHERE sector IS NOT NULL AND is_active = true ORDER BY sector"
        )
        return [row["sector"] for row in rows]

    async def get_symbols(self, asset_ids: List[UUID]) -> dict:
        """
        Get symbols for multiple asset IDs

        Args:
            asset_ids: List of asset UUIDs

        Returns:
            Dict mapping asset_id -> symbol
        """
        rows = await self.db.fetch(
            "SELECT asset_id, symbol FROM assets WHERE asset_id = ANY($1)",
            asset_ids
        )
        return {row["asset_id"]: row["symbol"] for row in rows}
