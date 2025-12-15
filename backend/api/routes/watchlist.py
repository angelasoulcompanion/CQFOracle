"""
Watchlist API Routes
Manage favorite tickers and watchlists
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from database import db

router = APIRouter()


# ========================================
# Request/Response Models
# ========================================

class WatchlistCreate(BaseModel):
    """Create watchlist request"""
    name: str
    description: Optional[str] = None


class WatchlistUpdate(BaseModel):
    """Update watchlist request"""
    name: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = None


class Watchlist(BaseModel):
    """Watchlist response"""
    watchlist_id: UUID
    name: str
    description: Optional[str] = None
    is_default: bool = False
    sort_order: int = 0
    item_count: int = 0
    created_at: datetime
    updated_at: datetime


class WatchlistItemCreate(BaseModel):
    """Add item to watchlist"""
    symbol: str
    asset_type: str = "us_stock"
    display_name: Optional[str] = None
    notes: Optional[str] = None
    alert_price_above: Optional[float] = None
    alert_price_below: Optional[float] = None


class WatchlistItemUpdate(BaseModel):
    """Update watchlist item"""
    asset_type: Optional[str] = None
    display_name: Optional[str] = None
    notes: Optional[str] = None
    alert_price_above: Optional[float] = None
    alert_price_below: Optional[float] = None
    sort_order: Optional[int] = None


class WatchlistItem(BaseModel):
    """Watchlist item response"""
    item_id: UUID
    watchlist_id: UUID
    symbol: str
    asset_type: str
    display_name: Optional[str] = None
    notes: Optional[str] = None
    alert_price_above: Optional[float] = None
    alert_price_below: Optional[float] = None
    sort_order: int = 0
    added_at: datetime

    # Real-time data (populated separately)
    current_price: Optional[float] = None
    change_percent: Optional[float] = None
    company_name: Optional[str] = None


class WatchlistWithItems(Watchlist):
    """Watchlist with all items"""
    items: List[WatchlistItem] = []


# ========================================
# Watchlist CRUD
# ========================================

@router.get("", response_model=List[Watchlist])
async def list_watchlists():
    """Get all watchlists"""
    rows = await db.fetch(
        """
        SELECT
            w.*,
            COUNT(wi.item_id) as item_count
        FROM watchlists w
        LEFT JOIN watchlist_items wi ON w.watchlist_id = wi.watchlist_id
        GROUP BY w.watchlist_id
        ORDER BY w.sort_order, w.name
        """
    )
    return [dict(row) for row in rows]


@router.get("/{watchlist_id}", response_model=WatchlistWithItems)
async def get_watchlist(watchlist_id: UUID, include_quotes: bool = True):
    """
    Get watchlist with items

    Args:
        watchlist_id: Watchlist UUID
        include_quotes: Include real-time quotes for items
    """
    # Get watchlist
    watchlist = await db.fetchrow(
        "SELECT * FROM watchlists WHERE watchlist_id = $1",
        watchlist_id
    )
    if not watchlist:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    # Get items
    items = await db.fetch(
        """
        SELECT wi.*
        FROM watchlist_items wi
        WHERE wi.watchlist_id = $1
        ORDER BY wi.sort_order, wi.added_at DESC
        """,
        watchlist_id
    )

    # Build response
    watchlist_dict = dict(watchlist)
    watchlist_dict['item_count'] = len(items)

    item_list = []
    for item in items:
        item_dict = dict(item)

        # Add quotes if requested
        if include_quotes:
            quote = await db.fetchrow(
                """
                SELECT current_price, change_percent, company_name
                FROM market_quotes_cache
                WHERE symbol = $1 AND cached_at > NOW() - INTERVAL '30 minutes'
                """,
                item['symbol']
            )
            if quote:
                item_dict['current_price'] = quote['current_price']
                item_dict['change_percent'] = quote['change_percent']
                item_dict['company_name'] = quote['company_name']

        item_list.append(item_dict)

    watchlist_dict['items'] = item_list

    return watchlist_dict


@router.post("", response_model=Watchlist)
async def create_watchlist(data: WatchlistCreate):
    """Create a new watchlist"""
    row = await db.fetchrow(
        """
        INSERT INTO watchlists (name, description)
        VALUES ($1, $2)
        RETURNING *, 0 as item_count
        """,
        data.name, data.description
    )
    return dict(row)


@router.put("/{watchlist_id}", response_model=Watchlist)
async def update_watchlist(watchlist_id: UUID, data: WatchlistUpdate):
    """Update a watchlist"""
    updates = []
    params = []
    param_idx = 1

    for field, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            updates.append(f"{field} = ${param_idx}")
            params.append(value)
            param_idx += 1

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    params.append(watchlist_id)
    query = f"""
        UPDATE watchlists
        SET {', '.join(updates)}, updated_at = NOW()
        WHERE watchlist_id = ${param_idx}
        RETURNING *, (SELECT COUNT(*) FROM watchlist_items WHERE watchlist_id = ${param_idx}) as item_count
    """

    row = await db.fetchrow(query, *params)
    if not row:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    return dict(row)


@router.delete("/{watchlist_id}")
async def delete_watchlist(watchlist_id: UUID):
    """Delete a watchlist"""
    # Check if it's the default watchlist
    watchlist = await db.fetchrow(
        "SELECT is_default FROM watchlists WHERE watchlist_id = $1",
        watchlist_id
    )
    if not watchlist:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    if watchlist['is_default']:
        raise HTTPException(status_code=400, detail="Cannot delete default watchlist")

    await db.execute(
        "DELETE FROM watchlists WHERE watchlist_id = $1",
        watchlist_id
    )

    return {"message": "Watchlist deleted"}


# ========================================
# Watchlist Items
# ========================================

@router.post("/{watchlist_id}/items", response_model=WatchlistItem)
async def add_item_to_watchlist(watchlist_id: UUID, data: WatchlistItemCreate):
    """Add a symbol to watchlist"""
    # Check watchlist exists
    watchlist = await db.fetchrow(
        "SELECT watchlist_id FROM watchlists WHERE watchlist_id = $1",
        watchlist_id
    )
    if not watchlist:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    # Add item
    try:
        row = await db.fetchrow(
            """
            INSERT INTO watchlist_items
            (watchlist_id, symbol, asset_type, display_name, notes, alert_price_above, alert_price_below)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING *
            """,
            watchlist_id, data.symbol.upper(), data.asset_type,
            data.display_name, data.notes, data.alert_price_above, data.alert_price_below
        )
        return dict(row)

    except Exception as e:
        if "unique" in str(e).lower():
            raise HTTPException(status_code=400, detail=f"{data.symbol} already in watchlist")
        raise


@router.delete("/{watchlist_id}/items/{symbol}")
async def remove_item_from_watchlist(watchlist_id: UUID, symbol: str):
    """Remove a symbol from watchlist"""
    result = await db.execute(
        "DELETE FROM watchlist_items WHERE watchlist_id = $1 AND symbol = $2",
        watchlist_id, symbol.upper()
    )

    if result == "DELETE 0":
        raise HTTPException(status_code=404, detail="Item not found in watchlist")

    return {"message": f"{symbol.upper()} removed from watchlist"}


@router.put("/{watchlist_id}/items/{symbol}", response_model=WatchlistItem)
async def update_watchlist_item(
    watchlist_id: UUID,
    symbol: str,
    data: WatchlistItemUpdate
):
    """Update item in watchlist (asset_type, display_name, notes, alerts, sort_order)"""
    updates = []
    params = []
    param_idx = 1

    for field, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            updates.append(f"{field} = ${param_idx}")
            params.append(value)
            param_idx += 1

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    params.append(watchlist_id)
    params.append(symbol.upper())

    query = f"""
        UPDATE watchlist_items
        SET {', '.join(updates)}
        WHERE watchlist_id = ${param_idx} AND symbol = ${param_idx + 1}
        RETURNING *
    """

    row = await db.fetchrow(query, *params)

    if not row:
        raise HTTPException(status_code=404, detail="Item not found in watchlist")

    return dict(row)


# ========================================
# Update Item by ID
# ========================================

@router.put("/items/{item_id}", response_model=WatchlistItem)
async def update_watchlist_item_by_id(item_id: UUID, data: WatchlistItemUpdate):
    """Update watchlist item by item_id (asset_type, display_name, notes, alerts, sort_order)"""
    updates = []
    params = []
    param_idx = 1

    for field, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            updates.append(f"{field} = ${param_idx}")
            params.append(value)
            param_idx += 1

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    params.append(item_id)

    query = f"""
        UPDATE watchlist_items
        SET {', '.join(updates)}
        WHERE item_id = ${param_idx}
        RETURNING *
    """

    row = await db.fetchrow(query, *params)

    if not row:
        raise HTTPException(status_code=404, detail="Watchlist item not found")

    return dict(row)


@router.get("/items/{item_id}", response_model=WatchlistItem)
async def get_watchlist_item_by_id(item_id: UUID):
    """Get watchlist item by item_id"""
    row = await db.fetchrow(
        "SELECT * FROM watchlist_items WHERE item_id = $1",
        item_id
    )

    if not row:
        raise HTTPException(status_code=404, detail="Watchlist item not found")

    return dict(row)


# ========================================
# Quick Add to Favorites
# ========================================

@router.post("/favorites/{symbol}")
async def add_to_favorites(symbol: str):
    """Quick add symbol to default favorites watchlist"""
    # Get default watchlist
    watchlist = await db.fetchrow(
        "SELECT watchlist_id FROM watchlists WHERE is_default = true LIMIT 1"
    )

    if not watchlist:
        raise HTTPException(status_code=404, detail="No default watchlist found")

    # Add item
    try:
        await db.execute(
            """
            INSERT INTO watchlist_items (watchlist_id, symbol)
            VALUES ($1, $2)
            ON CONFLICT (watchlist_id, symbol) DO NOTHING
            """,
            watchlist['watchlist_id'], symbol.upper()
        )
        return {"message": f"{symbol.upper()} added to favorites", "symbol": symbol.upper()}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/favorites/{symbol}")
async def remove_from_favorites(symbol: str):
    """Remove symbol from default favorites watchlist"""
    watchlist = await db.fetchrow(
        "SELECT watchlist_id FROM watchlists WHERE is_default = true LIMIT 1"
    )

    if not watchlist:
        raise HTTPException(status_code=404, detail="No default watchlist found")

    await db.execute(
        "DELETE FROM watchlist_items WHERE watchlist_id = $1 AND symbol = $2",
        watchlist['watchlist_id'], symbol.upper()
    )

    return {"message": f"{symbol.upper()} removed from favorites"}


@router.get("/favorites/check/{symbol}")
async def check_favorite(symbol: str):
    """Check if symbol is in favorites"""
    row = await db.fetchrow(
        """
        SELECT wi.item_id
        FROM watchlist_items wi
        JOIN watchlists w ON wi.watchlist_id = w.watchlist_id
        WHERE w.is_default = true AND wi.symbol = $1
        """,
        symbol.upper()
    )

    return {"symbol": symbol.upper(), "is_favorite": row is not None}
