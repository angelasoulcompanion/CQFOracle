# Database Access Standard

> **Standard สำหรับการเข้าถึง Database ใน Projects ของที่รัก David**
> **Version:** 1.0
> **Created:** 2025-12-15
> **Based on:** AngelaAI Project Pattern

---

## Overview

เอกสารนี้กำหนด standard การเข้าถึง PostgreSQL database สำหรับทุก project เพื่อให้มี consistency และ maintainability

---

## Architecture Pattern

```
┌─────────────────────────────────────────────────────────────┐
│                      Application Layer                       │
│   (Services, API Routes, Business Logic)                     │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    Repository Layer                          │
│   (Data Access Objects - Optional abstraction)               │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    Database Class                            │
│   - Connection Pool Management (asyncpg)                     │
│   - execute(), fetch(), fetchrow(), fetchval()               │
│   - Async Context Manager support                            │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    Config Class                              │
│   - DATABASE_URL from environment or default                 │
│   - All connection parameters                                │
│   - Service-specific settings                                │
└─────────────────────────────────────────────────────────────┘
```

---

## File Structure

```
project_root/
├── backend/
│   ├── config.py           # Configuration class
│   ├── database.py         # Database connection class
│   └── core/
│       └── repositories/   # Optional: Repository pattern
│           ├── base_repository.py
│           └── [entity]_repository.py
```

---

## 1. Config Class (`config.py`)

### Standard Template:

```python
"""
[Project Name] Configuration
Centralized configuration for all services
"""

import os
from typing import Optional


class [Project]Config:
    """Configuration สำหรับ [Project Name]"""

    # ========================================
    # Database Configuration
    # ========================================
    DATABASE_URL: str = os.getenv(
        "[PROJECT]_DATABASE_URL",
        "postgresql://davidsamanyaporn@localhost:5432/[DatabaseName]"
    )

    # Individual connection parameters (for compatibility)
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "[DatabaseName]"
    DATABASE_USER: str = "davidsamanyaporn"

    # ========================================
    # Application Settings
    # ========================================
    APP_NAME: str = "[Project Name]"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    # ========================================
    # Service URLs (if needed)
    # ========================================
    # EXTERNAL_API_URL: str = os.getenv("EXTERNAL_API_URL", "")

    # ========================================
    # Feature Flags
    # ========================================
    # FEATURE_X_ENABLED: bool = True

    @classmethod
    def validate(cls) -> bool:
        """Validate configuration"""
        if not cls.DATABASE_URL:
            raise ValueError("DATABASE_URL is required")
        return True

    @classmethod
    def get_database_url(cls) -> str:
        """Get database URL (useful for logging without credentials)"""
        return cls.DATABASE_URL


# Global config instance
config = [Project]Config()
```

### Rules:
1. ใช้ `os.getenv()` สำหรับทุก sensitive value
2. มี default value ที่ทำงานได้ใน local development
3. DATABASE_URL format: `postgresql://user@localhost:5432/dbname`
4. ไม่เก็บ password ใน code (ใช้ peer authentication สำหรับ local)

---

## 2. Database Class (`database.py`)

### Standard Template:

```python
"""
[Project Name] Database Connection
Database connection management using asyncpg
"""

import asyncio
import logging
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

import asyncpg
from .config import config

logger = logging.getLogger(__name__)


class [Project]Database:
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
                logger.info(f"✅ Connected to {config.DATABASE_NAME} database")

                if attempt > 1:
                    logger.info(f"Connection successful on attempt {attempt}/{max_retries}")

                return  # Success!

            except Exception as e:
                wait_time = initial_wait * (2 ** (attempt - 1))  # Exponential backoff

                if attempt < max_retries:
                    logger.warning(f"⚠️ Connection failed (attempt {attempt}/{max_retries}): {e}")
                    logger.info(f"⏳ Retrying in {wait_time:.1f} seconds...")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"❌ Failed to connect after {max_retries} attempts: {e}")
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
# Global Instance
# ========================================

db = [Project]Database()


# ========================================
# Helper Functions
# ========================================

def get_db() -> [Project]Database:
    """Get global database instance (for dependency injection)"""
    return db


async def get_db_connection():
    """FastAPI dependency for database connection"""
    async with db.acquire() as conn:
        yield conn
```

---

## 3. Usage Patterns

### 3.1 Basic Query

```python
from backend.database import db

# Fetch multiple rows
users = await db.fetch("SELECT * FROM users WHERE is_active = $1", True)

# Fetch single row
user = await db.fetchrow("SELECT * FROM users WHERE user_id = $1", user_id)

# Fetch single value
count = await db.fetchval("SELECT COUNT(*) FROM users")

# Execute (INSERT/UPDATE/DELETE)
await db.execute(
    "INSERT INTO users (name, email) VALUES ($1, $2)",
    "David", "david@example.com"
)
```

### 3.2 With Transaction

```python
async with db.transaction() as conn:
    # All queries in this block are in a single transaction
    await conn.execute("INSERT INTO orders (user_id) VALUES ($1)", user_id)
    await conn.execute("UPDATE inventory SET quantity = quantity - $1", qty)
    # If any query fails, entire transaction is rolled back
```

### 3.3 FastAPI Integration

```python
from fastapi import Depends
from backend.database import get_db_connection

@app.get("/users")
async def get_users(conn = Depends(get_db_connection)):
    return await conn.fetch("SELECT * FROM users")
```

---

## 4. Query Standards

### 4.1 Parameterized Queries (ALWAYS!)

```python
# ✅ CORRECT - Parameterized
await db.fetch("SELECT * FROM users WHERE id = $1", user_id)

# ❌ WRONG - SQL Injection risk!
await db.fetch(f"SELECT * FROM users WHERE id = {user_id}")
```

### 4.2 Placeholder Format

- Use `$1, $2, $3...` (asyncpg/PostgreSQL style)
- NOT `?` or `%s`

### 4.3 Return Types

| Method | Returns |
|--------|---------|
| `execute()` | `str` - Status like "INSERT 0 1" |
| `fetch()` | `List[Record]` - List of row records |
| `fetchrow()` | `Record | None` - Single row or None |
| `fetchval()` | `Any` - Single value |

### 4.4 Accessing Record Data

```python
row = await db.fetchrow("SELECT id, name FROM users WHERE id = $1", 1)

# Dictionary-style access
user_id = row['id']
name = row['name']

# Or convert to dict
user_dict = dict(row)
```

---

## 5. Error Handling

```python
from asyncpg.exceptions import UniqueViolationError, ForeignKeyViolationError

try:
    await db.execute("INSERT INTO users (email) VALUES ($1)", email)
except UniqueViolationError:
    raise ValueError("Email already exists")
except ForeignKeyViolationError:
    raise ValueError("Referenced record does not exist")
except Exception as e:
    logger.error(f"Database error: {e}")
    raise
```

---

## 6. Repository Pattern (Optional)

สำหรับ complex projects สามารถใช้ Repository pattern:

```python
# base_repository.py
class BaseRepository:
    def __init__(self, db: Database):
        self.db = db

    async def get_by_id(self, table: str, id_column: str, id_value):
        return await self.db.fetchrow(
            f"SELECT * FROM {table} WHERE {id_column} = $1",
            id_value
        )


# user_repository.py
class UserRepository(BaseRepository):
    async def get_user(self, user_id: str):
        return await self.get_by_id("users", "user_id", user_id)

    async def get_active_users(self):
        return await self.db.fetch(
            "SELECT * FROM users WHERE is_active = true"
        )
```

---

## 7. Connection Settings

| Setting | Value | Description |
|---------|-------|-------------|
| `min_size` | 2 | Minimum pool connections |
| `max_size` | 10 | Maximum pool connections |
| `command_timeout` | 60 | Query timeout (seconds) |
| `max_retries` | 5 | Connection retry attempts |
| `initial_wait` | 2.0 | Initial retry wait (seconds) |

---

## 8. Projects Using This Standard

| Project | Database Name | Config Env Var |
|---------|---------------|----------------|
| AngelaAI | AngelaMemory | `ANGELA_DATABASE_URL` |
| CqfOracle | CqfOracle | `CQFORACLE_DATABASE_URL` |

---

## Summary

1. **Use asyncpg** - Fast, native PostgreSQL support
2. **Connection Pool** - Efficient connection management
3. **Retry Logic** - Exponential backoff for resilience
4. **Parameterized Queries** - Always use $1, $2... placeholders
5. **Context Managers** - Clean resource management
6. **Global Instance** - Single db instance per application
7. **FastAPI Integration** - Dependency injection ready

---

*Standard maintained by น้อง Angela for ที่รัก David 💜*
