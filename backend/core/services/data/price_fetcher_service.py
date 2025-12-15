"""
Price Fetcher Service
Fetch historical prices from various data sources
"""

import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import List, Dict, Optional
from uuid import UUID

from config import config

logger = logging.getLogger(__name__)


@dataclass
class FetchResult:
    """Result of price fetch operation"""
    symbol: str
    records_fetched: int
    records_inserted: int
    start_date: date
    end_date: date
    source: str
    success: bool
    error: str = ""


@dataclass
class AssetInfo:
    """Asset information from data source"""
    symbol: str
    name: str
    exchange: str
    currency: str
    asset_type: str
    sector: str
    industry: str
    country: str
    market_cap: float = 0
    metadata: dict = None


class PriceFetcherService:
    """
    Service for fetching price data from external sources

    Supports:
    - Yahoo Finance (via yfinance)
    - Custom data sources

    Features:
    - Automatic symbol mapping for Thai stocks
    - Batch fetching for multiple symbols
    - Incremental updates
    """

    def __init__(self, asset_repository, price_repository):
        """
        Initialize with repositories

        Args:
            asset_repository: AssetRepository instance
            price_repository: PriceRepository instance
        """
        self.asset_repo = asset_repository
        self.price_repo = price_repository

    async def fetch_yahoo_prices(
        self,
        asset_id: UUID,
        days: int = 365
    ) -> FetchResult:
        """
        Fetch historical prices from Yahoo Finance

        Args:
            asset_id: Asset UUID
            days: Number of days to fetch

        Returns:
            FetchResult
        """
        try:
            import yfinance as yf
        except ImportError:
            return FetchResult(
                symbol="",
                records_fetched=0,
                records_inserted=0,
                start_date=date.today(),
                end_date=date.today(),
                source="yahoo_finance",
                success=False,
                error="yfinance not installed. Run: pip install yfinance"
            )

        # Get asset info
        asset = await self.asset_repo.get_by_id(asset_id)
        if not asset:
            return FetchResult(
                symbol="",
                records_fetched=0,
                records_inserted=0,
                start_date=date.today(),
                end_date=date.today(),
                source="yahoo_finance",
                success=False,
                error="Asset not found"
            )

        symbol = asset["symbol"]

        try:
            # Fetch from Yahoo
            ticker = yf.Ticker(symbol)
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            hist = ticker.history(start=start_date, end=end_date)

            if hist.empty:
                return FetchResult(
                    symbol=symbol,
                    records_fetched=0,
                    records_inserted=0,
                    start_date=start_date.date(),
                    end_date=end_date.date(),
                    source="yahoo_finance",
                    success=False,
                    error=f"No data found for {symbol}"
                )

            # Insert prices
            inserted = 0
            for idx, row in hist.iterrows():
                try:
                    await self.price_repo.upsert_price(
                        asset_id=asset_id,
                        price_date=idx.date(),
                        open_price=float(row["Open"]),
                        high_price=float(row["High"]),
                        low_price=float(row["Low"]),
                        close_price=float(row["Close"]),
                        volume=int(row["Volume"]),
                        adj_close=float(row["Close"]),
                        dividends=float(row.get("Dividends", 0)),
                        stock_splits=float(row.get("Stock Splits", 1)),
                        source="yahoo_finance"
                    )
                    inserted += 1
                except Exception as e:
                    logger.warning(f"Error inserting price for {symbol} on {idx.date()}: {e}")
                    continue

            return FetchResult(
                symbol=symbol,
                records_fetched=len(hist),
                records_inserted=inserted,
                start_date=hist.index[0].date(),
                end_date=hist.index[-1].date(),
                source="yahoo_finance",
                success=True
            )

        except Exception as e:
            logger.error(f"Error fetching {symbol}: {e}")
            return FetchResult(
                symbol=symbol,
                records_fetched=0,
                records_inserted=0,
                start_date=date.today(),
                end_date=date.today(),
                source="yahoo_finance",
                success=False,
                error=str(e)
            )

    async def fetch_multiple(
        self,
        asset_ids: List[UUID],
        days: int = 365
    ) -> List[FetchResult]:
        """
        Fetch prices for multiple assets

        Args:
            asset_ids: List of asset UUIDs
            days: Number of days to fetch

        Returns:
            List of FetchResult
        """
        results = []
        for asset_id in asset_ids:
            result = await self.fetch_yahoo_prices(asset_id, days)
            results.append(result)
        return results

    async def update_all_assets(
        self,
        days: int = 30
    ) -> Dict:
        """
        Update prices for all active assets

        Args:
            days: Number of days to fetch (default 30 for incremental)

        Returns:
            Summary dict with success/failure counts
        """
        assets = await self.asset_repo.get_active(limit=1000)

        success_count = 0
        fail_count = 0
        errors = []

        for asset in assets:
            result = await self.fetch_yahoo_prices(asset["asset_id"], days)
            if result.success:
                success_count += 1
            else:
                fail_count += 1
                errors.append({"symbol": result.symbol, "error": result.error})

        return {
            "total": len(assets),
            "success": success_count,
            "failed": fail_count,
            "errors": errors
        }

    async def get_asset_info_from_yahoo(
        self,
        symbol: str
    ) -> Optional[AssetInfo]:
        """
        Get asset information from Yahoo Finance

        Args:
            symbol: Asset symbol (e.g., 'AAPL', 'PTT.BK')

        Returns:
            AssetInfo or None
        """
        try:
            import yfinance as yf
        except ImportError:
            logger.error("yfinance not installed")
            return None

        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info

            if not info or info.get("regularMarketPrice") is None:
                return None

            # Determine asset type
            quote_type = info.get("quoteType", "").upper()
            asset_type_map = {
                "EQUITY": "thai_stock" if ".BK" in symbol else "us_stock",
                "ETF": "etf",
                "CRYPTOCURRENCY": "crypto",
                "CURRENCY": "forex",
                "INDEX": "index",
                "MUTUALFUND": "mutual_fund"
            }
            asset_type = asset_type_map.get(quote_type, "other")

            return AssetInfo(
                symbol=symbol,
                name=info.get("longName") or info.get("shortName", symbol),
                exchange=info.get("exchange", ""),
                currency=info.get("currency", "USD"),
                asset_type=asset_type,
                sector=info.get("sector", ""),
                industry=info.get("industry", ""),
                country=info.get("country", ""),
                market_cap=info.get("marketCap", 0),
                metadata={
                    "pe_ratio": info.get("trailingPE"),
                    "dividend_yield": info.get("dividendYield"),
                    "52_week_high": info.get("fiftyTwoWeekHigh"),
                    "52_week_low": info.get("fiftyTwoWeekLow"),
                    "avg_volume": info.get("averageVolume")
                }
            )

        except Exception as e:
            logger.error(f"Error getting info for {symbol}: {e}")
            return None

    async def create_asset_from_yahoo(
        self,
        symbol: str
    ) -> Optional[dict]:
        """
        Create a new asset from Yahoo Finance data

        Args:
            symbol: Asset symbol

        Returns:
            Created asset dict or None
        """
        info = await self.get_asset_info_from_yahoo(symbol)
        if not info:
            return None

        # Check if already exists
        existing = await self.asset_repo.get_by_symbol(symbol)
        if existing:
            return existing

        # Create asset
        asset = await self.asset_repo.create(
            symbol=info.symbol,
            name=info.name,
            asset_type=info.asset_type,
            exchange=info.exchange,
            currency=info.currency,
            sector=info.sector,
            industry=info.industry,
            country=info.country,
            metadata=info.metadata
        )

        return asset

    async def search_yahoo(
        self,
        query: str,
        limit: int = 10
    ) -> List[Dict]:
        """
        Search for assets on Yahoo Finance

        Note: yfinance doesn't have native search, this is a workaround

        Args:
            query: Search query
            limit: Max results

        Returns:
            List of matching symbols with info
        """
        try:
            import yfinance as yf
        except ImportError:
            return []

        # For Thai stocks, try with .BK suffix
        symbols_to_try = [query]
        if not query.endswith(".BK"):
            symbols_to_try.append(f"{query}.BK")

        results = []
        for symbol in symbols_to_try:
            info = await self.get_asset_info_from_yahoo(symbol)
            if info:
                results.append({
                    "symbol": info.symbol,
                    "name": info.name,
                    "exchange": info.exchange,
                    "asset_type": info.asset_type,
                    "currency": info.currency
                })

        return results[:limit]

    def get_yahoo_symbol(self, symbol: str, exchange: str = None) -> str:
        """
        Convert symbol to Yahoo Finance format

        Args:
            symbol: Asset symbol
            exchange: Exchange name

        Returns:
            Yahoo Finance compatible symbol
        """
        # Thai stocks
        if exchange in ["SET", "MAI"] or symbol.endswith(".BK"):
            if not symbol.endswith(".BK"):
                return f"{symbol}.BK"
            return symbol

        # US stocks - usually no suffix needed
        return symbol
