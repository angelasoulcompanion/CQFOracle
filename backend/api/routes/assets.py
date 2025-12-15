"""
Assets API Routes
CRUD operations for assets and price data
"""

import json
from datetime import date, timedelta
from typing import List, Optional, Dict, Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Depends

from database import db
from core.entities.asset import Asset, AssetCreate, AssetUpdate, AssetType, AssetWithPrice
from core.entities.price import PriceSeries, PriceData

router = APIRouter()


def parse_asset_row(row) -> Dict[str, Any]:
    """Convert database row to dict with proper JSON parsing for metadata field"""
    asset = dict(row)
    # asyncpg may return JSONB as string, need to parse it
    if isinstance(asset.get('metadata'), str):
        try:
            asset['metadata'] = json.loads(asset['metadata']) if asset['metadata'] else {}
        except (json.JSONDecodeError, TypeError):
            asset['metadata'] = {}
    elif asset.get('metadata') is None:
        asset['metadata'] = {}
    return asset


# ========================================
# Asset CRUD
# ========================================

@router.get("", response_model=List[Asset])
async def list_assets(
    asset_type: Optional[AssetType] = None,
    sector: Optional[str] = None,
    is_active: bool = True,
    limit: int = Query(100, le=500),
    offset: int = 0
):
    """List all assets with optional filters"""
    query = """
        SELECT * FROM assets
        WHERE is_active = $1
    """
    params = [is_active]
    param_idx = 2

    if asset_type:
        query += f" AND asset_type = ${param_idx}"
        params.append(asset_type.value)
        param_idx += 1

    if sector:
        query += f" AND sector = ${param_idx}"
        params.append(sector)
        param_idx += 1

    query += f" ORDER BY symbol LIMIT ${param_idx} OFFSET ${param_idx + 1}"
    params.extend([limit, offset])

    rows = await db.fetch(query, *params)
    return [parse_asset_row(row) for row in rows]


@router.get("/{asset_id}", response_model=Asset)
async def get_asset(asset_id: UUID):
    """Get asset by ID"""
    row = await db.fetchrow(
        "SELECT * FROM assets WHERE asset_id = $1",
        asset_id
    )
    if not row:
        raise HTTPException(status_code=404, detail="Asset not found")
    return parse_asset_row(row)


@router.post("", response_model=Asset)
async def create_asset(asset: AssetCreate):
    """Create a new asset"""
    # Convert metadata dict to JSON string for asyncpg
    metadata_json = json.dumps(asset.metadata) if asset.metadata else '{}'
    row = await db.fetchrow(
        """
        INSERT INTO assets (symbol, name, asset_type, exchange, currency, sector, industry, country, metadata)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9::jsonb)
        RETURNING *
        """,
        asset.symbol, asset.name, asset.asset_type.value, asset.exchange,
        asset.currency, asset.sector, asset.industry, asset.country,
        metadata_json
    )
    return parse_asset_row(row)


@router.put("/{asset_id}", response_model=Asset)
async def update_asset(asset_id: UUID, asset: AssetUpdate):
    """Update an asset"""
    # Build dynamic update query
    updates = []
    params = []
    param_idx = 1

    for field, value in asset.model_dump(exclude_unset=True).items():
        if value is not None:
            if field == "asset_type":
                value = value.value
            updates.append(f"{field} = ${param_idx}")
            params.append(value)
            param_idx += 1

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    params.append(asset_id)
    query = f"""
        UPDATE assets SET {', '.join(updates)}, updated_at = NOW()
        WHERE asset_id = ${param_idx}
        RETURNING *
    """

    row = await db.fetchrow(query, *params)
    if not row:
        raise HTTPException(status_code=404, detail="Asset not found")
    return parse_asset_row(row)


@router.delete("/{asset_id}")
async def delete_asset(asset_id: UUID):
    """Soft delete an asset (set is_active = false)"""
    result = await db.execute(
        "UPDATE assets SET is_active = false WHERE asset_id = $1",
        asset_id
    )
    if result == "UPDATE 0":
        raise HTTPException(status_code=404, detail="Asset not found")
    return {"message": "Asset deactivated"}


# ========================================
# Price Data
# ========================================

@router.get("/{asset_id}/prices", response_model=PriceSeries)
async def get_asset_prices(
    asset_id: UUID,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    limit: int = Query(365, le=2000)
):
    """Get historical prices for an asset"""
    # Get asset info
    asset = await db.fetchrow(
        "SELECT symbol FROM assets WHERE asset_id = $1",
        asset_id
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    # Default date range
    if not end_date:
        end_date = date.today()
    if not start_date:
        start_date = end_date - timedelta(days=limit)

    rows = await db.fetch(
        """
        SELECT date, open_price, high_price, low_price, close_price, adj_close, volume
        FROM historical_prices
        WHERE asset_id = $1 AND date BETWEEN $2 AND $3
        ORDER BY date ASC
        LIMIT $4
        """,
        asset_id, start_date, end_date, limit
    )

    prices = [PriceData(**dict(row)) for row in rows]

    return PriceSeries(
        asset_id=asset_id,
        symbol=asset["symbol"],
        prices=prices,
        start_date=start_date,
        end_date=end_date,
        count=len(prices)
    )


@router.post("/{asset_id}/fetch")
async def fetch_prices_from_yahoo(
    asset_id: UUID,
    days: int = Query(365, le=3650, description="Number of days to fetch")
):
    """Fetch historical prices from Yahoo Finance"""
    # Get asset
    asset = await db.fetchrow(
        "SELECT symbol, exchange FROM assets WHERE asset_id = $1",
        asset_id
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    try:
        import yfinance as yf
        from datetime import datetime

        # Construct Yahoo symbol
        symbol = asset["symbol"]

        # Fetch data
        ticker = yf.Ticker(symbol)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        hist = ticker.history(start=start_date, end=end_date)

        if hist.empty:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")

        # Insert prices
        inserted = 0
        for idx, row in hist.iterrows():
            try:
                await db.execute(
                    """
                    INSERT INTO historical_prices
                    (asset_id, date, open_price, high_price, low_price, close_price, adj_close, volume, dividends, stock_splits)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                    ON CONFLICT (asset_id, date) DO UPDATE SET
                        open_price = EXCLUDED.open_price,
                        high_price = EXCLUDED.high_price,
                        low_price = EXCLUDED.low_price,
                        close_price = EXCLUDED.close_price,
                        adj_close = EXCLUDED.adj_close,
                        volume = EXCLUDED.volume,
                        fetched_at = NOW()
                    """,
                    asset_id,
                    idx.date(),
                    float(row["Open"]),
                    float(row["High"]),
                    float(row["Low"]),
                    float(row["Close"]),
                    float(row["Close"]),  # adj_close
                    int(row["Volume"]),
                    float(row.get("Dividends", 0)),
                    float(row.get("Stock Splits", 1))
                )
                inserted += 1
            except Exception as e:
                continue

        return {
            "message": f"Fetched {inserted} price records for {symbol}",
            "symbol": symbol,
            "records": inserted
        }

    except ImportError:
        raise HTTPException(status_code=500, detail="yfinance not installed")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========================================
# Search
# ========================================

@router.get("/search/", response_model=List[Asset])
async def search_assets(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(20, le=100)
):
    """Search assets by symbol or name"""
    rows = await db.fetch(
        """
        SELECT * FROM assets
        WHERE is_active = true
        AND (symbol ILIKE $1 OR name ILIKE $1)
        ORDER BY
            CASE WHEN symbol ILIKE $2 THEN 0 ELSE 1 END,
            symbol
        LIMIT $3
        """,
        f"%{q}%", f"{q}%", limit
    )
    return [parse_asset_row(row) for row in rows]
