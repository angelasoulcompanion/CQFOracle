"""
CqfOracle Database Connection
Database connection management using asyncpg

Standard: DATABASE_ACCESS_STANDARD.md
Based on: AngelaAI/angela_core/database.py pattern
"""

import asyncio
import logging
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

import asyncpg
from config import config

logger = logging.getLogger(__name__)


class CqfOracleDatabase:
    """Database connection manager using asyncpg connection pool"""

    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None

    # ========================================
    # Connection Management
    # ========================================

    async def connect(self, max_retries: int = 5, initial_wait: float = 2.0):
        """
        Create connection pool with retry logic and exponential backoff

        Args:
            max_retries: Maximum connection attempts (default: 5)
            initial_wait: Initial wait time in seconds (default: 2.0)

        Raises:
            Exception: If connection fails after all retries
        """
        for attempt in range(1, max_retries + 1):
            try:
                self.pool = await asyncpg.create_pool(
                    config.DATABASE_URL,
                    min_size=2,
                    max_size=10,
                    command_timeout=60
                )
                logger.info(f"Connected to {config.DATABASE_NAME} database")

                if attempt > 1:
                    logger.info(f"Connection successful on attempt {attempt}/{max_retries}")

                return  # Success!

            except Exception as e:
                wait_time = initial_wait * (2 ** (attempt - 1))  # Exponential backoff

                if attempt < max_retries:
                    logger.warning(f"Connection failed (attempt {attempt}/{max_retries}): {e}")
                    logger.info(f"Retrying in {wait_time:.1f} seconds...")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"Failed to connect after {max_retries} attempts: {e}")
                    raise

    async def disconnect(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info(f"Disconnected from {config.DATABASE_NAME}")

    # ========================================
    # Connection Acquisition
    # ========================================

    @asynccontextmanager
    async def acquire(self):
        """Acquire connection from pool as context manager"""
        if not self.pool:
            await self.connect()

        async with self.pool.acquire() as connection:
            yield connection

    # ========================================
    # Query Methods
    # ========================================

    async def execute(self, query: str, *args) -> str:
        """
        Execute query (INSERT, UPDATE, DELETE)

        Args:
            query: SQL query with $1, $2... placeholders
            *args: Query parameters

        Returns:
            Status string (e.g., "INSERT 0 1")
        """
        async with self.acquire() as conn:
            return await conn.execute(query, *args)

    async def fetch(self, query: str, *args) -> List[asyncpg.Record]:
        """
        Fetch multiple rows

        Args:
            query: SQL query
            *args: Query parameters

        Returns:
            List of Record objects
        """
        async with self.acquire() as conn:
            return await conn.fetch(query, *args)

    async def fetchrow(self, query: str, *args) -> Optional[asyncpg.Record]:
        """
        Fetch single row

        Args:
            query: SQL query
            *args: Query parameters

        Returns:
            Single Record or None
        """
        async with self.acquire() as conn:
            return await conn.fetchrow(query, *args)

    async def fetchval(self, query: str, *args) -> Any:
        """
        Fetch single value

        Args:
            query: SQL query
            *args: Query parameters

        Returns:
            Single value from first column of first row
        """
        async with self.acquire() as conn:
            return await conn.fetchval(query, *args)

    # ========================================
    # Batch Operations
    # ========================================

    async def executemany(self, query: str, args_list: List[tuple]) -> None:
        """
        Execute query multiple times with different parameters

        Args:
            query: SQL query with $1, $2... placeholders
            args_list: List of parameter tuples
        """
        async with self.acquire() as conn:
            await conn.executemany(query, args_list)

    async def copy_records_to_table(
        self,
        table_name: str,
        records: List[tuple],
        columns: List[str]
    ) -> str:
        """
        Bulk insert using PostgreSQL COPY (fastest method)

        Args:
            table_name: Target table name
            records: List of tuples to insert
            columns: List of column names

        Returns:
            Status string
        """
        async with self.acquire() as conn:
            return await conn.copy_records_to_table(
                table_name,
                records=records,
                columns=columns
            )

    # ========================================
    # Transaction Support
    # ========================================

    @asynccontextmanager
    async def transaction(self):
        """
        Execute queries within a transaction

        Usage:
            async with db.transaction() as conn:
                await conn.execute("INSERT INTO ...")
                await conn.execute("UPDATE ...")
        """
        async with self.acquire() as conn:
            async with conn.transaction():
                yield conn

    # ========================================
    # Context Manager Support
    # ========================================

    async def __aenter__(self):
        """Support async context manager - returns connection"""
        if not self.pool:
            await self.connect()
        self._current_connection = await self.pool.acquire()
        return self._current_connection

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Release connection back to pool"""
        if hasattr(self, '_current_connection'):
            await self.pool.release(self._current_connection)
            delattr(self, '_current_connection')

    # ========================================
    # Utility Methods
    # ========================================

    async def table_exists(self, table_name: str) -> bool:
        """Check if a table exists"""
        result = await self.fetchval(
            """
            SELECT EXISTS (
                SELECT FROM information_schema.tables
                WHERE table_name = $1
            )
            """,
            table_name
        )
        return result

    async def get_table_count(self, table_name: str) -> int:
        """Get row count of a table"""
        return await self.fetchval(f"SELECT COUNT(*) FROM {table_name}")

    async def health_check(self) -> Dict[str, Any]:
        """
        Perform database health check

        Returns:
            Dictionary with health status
        """
        try:
            version = await self.fetchval("SELECT version()")
            return {
                "status": "healthy",
                "database": config.DATABASE_NAME,
                "version": version,
                "pool_size": self.pool.get_size() if self.pool else 0,
                "pool_free": self.pool.get_idle_size() if self.pool else 0
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "database": config.DATABASE_NAME,
                "error": str(e)
            }


# ========================================
# Global Instance
# ========================================

db = CqfOracleDatabase()


# ========================================
# Helper Functions
# ========================================

def get_db() -> CqfOracleDatabase:
    """Get global database instance"""
    return db


async def get_db_connection():
    """FastAPI dependency for database connection"""
    async with db.acquire() as conn:
        yield conn


# ========================================
# Lifespan Management (for FastAPI)
# ========================================

async def startup():
    """Call on application startup"""
    await db.connect()
    logger.info(f"CqfOracle database connected")


async def shutdown():
    """Call on application shutdown"""
    await db.disconnect()
    logger.info(f"CqfOracle database disconnected")
