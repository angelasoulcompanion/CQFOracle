"""
Base Repository
Abstract base class for all repositories
"""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar, List, Optional, Any
from uuid import UUID

T = TypeVar("T")


class BaseRepository(ABC, Generic[T]):
    """
    Abstract base repository with common CRUD operations

    All repositories should inherit from this class and implement
    the abstract methods for their specific entity type.
    """

    def __init__(self, db):
        """
        Initialize repository with database connection

        Args:
            db: CqfOracleDatabase instance
        """
        self.db = db

    @property
    @abstractmethod
    def table_name(self) -> str:
        """Return the table name for this repository"""
        pass

    @property
    @abstractmethod
    def id_column(self) -> str:
        """Return the primary key column name"""
        pass

    async def get_by_id(self, entity_id: UUID) -> Optional[dict]:
        """
        Get entity by ID

        Args:
            entity_id: UUID of the entity

        Returns:
            Entity dict or None if not found
        """
        row = await self.db.fetchrow(
            f"SELECT * FROM {self.table_name} WHERE {self.id_column} = $1",
            entity_id
        )
        return dict(row) if row else None

    async def get_all(
        self,
        limit: int = 100,
        offset: int = 0,
        order_by: str = None
    ) -> List[dict]:
        """
        Get all entities with pagination

        Args:
            limit: Maximum number of records
            offset: Number of records to skip
            order_by: Column to order by

        Returns:
            List of entity dicts
        """
        order_clause = f"ORDER BY {order_by}" if order_by else ""
        rows = await self.db.fetch(
            f"SELECT * FROM {self.table_name} {order_clause} LIMIT $1 OFFSET $2",
            limit, offset
        )
        return [dict(row) for row in rows]

    async def exists(self, entity_id: UUID) -> bool:
        """Check if entity exists"""
        result = await self.db.fetchval(
            f"SELECT EXISTS(SELECT 1 FROM {self.table_name} WHERE {self.id_column} = $1)",
            entity_id
        )
        return result

    async def count(self, where_clause: str = None, *args) -> int:
        """
        Count entities

        Args:
            where_clause: Optional WHERE clause (without 'WHERE' keyword)
            *args: Parameters for the WHERE clause

        Returns:
            Count of entities
        """
        if where_clause:
            query = f"SELECT COUNT(*) FROM {self.table_name} WHERE {where_clause}"
            return await self.db.fetchval(query, *args)
        return await self.db.fetchval(f"SELECT COUNT(*) FROM {self.table_name}")

    async def delete(self, entity_id: UUID) -> bool:
        """
        Delete entity by ID

        Args:
            entity_id: UUID of the entity

        Returns:
            True if deleted, False if not found
        """
        result = await self.db.execute(
            f"DELETE FROM {self.table_name} WHERE {self.id_column} = $1",
            entity_id
        )
        return result != "DELETE 0"

    async def soft_delete(self, entity_id: UUID) -> bool:
        """
        Soft delete entity (set is_active = false)

        Args:
            entity_id: UUID of the entity

        Returns:
            True if updated, False if not found
        """
        result = await self.db.execute(
            f"UPDATE {self.table_name} SET is_active = false WHERE {self.id_column} = $1",
            entity_id
        )
        return result != "UPDATE 0"
