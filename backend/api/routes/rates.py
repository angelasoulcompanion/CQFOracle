"""
Risk-Free Rates API Routes
Auto-fetch from Yahoo Finance with caching
"""

from datetime import datetime, timedelta
from typing import Dict, Optional
from fastapi import APIRouter

router = APIRouter()

# Cache for rates (avoid frequent API calls)
_rates_cache: Dict[str, dict] = {}
_cache_duration = timedelta(hours=1)  # Cache for 1 hour


async def fetch_us_treasury_rate() -> dict:
    """Fetch 13-Week US Treasury Bill rate from Yahoo Finance (^IRX)"""
    import yfinance as yf

    try:
        ticker = yf.Ticker("^IRX")
        # Get current price (which is the yield in %)
        hist = ticker.history(period="1d")
        if not hist.empty:
            # ^IRX is already in percentage (e.g., 4.35 means 4.35%)
            rate_percent = float(hist['Close'].iloc[-1])
            return {
                "key": "us",
                "name": "13-Week US Treasury Bill",
                "symbol": "^IRX",
                "rate": rate_percent / 100,  # Convert to decimal (0.0435)
                "rate_percent": rate_percent,
                "source": "Yahoo Finance",
                "fetched_at": datetime.now().isoformat(),
                "is_live": True
            }
    except Exception as e:
        print(f"Error fetching ^IRX: {e}")

    # Fallback to static rate
    return {
        "key": "us",
        "name": "13-Week US Treasury Bill",
        "symbol": "^IRX",
        "rate": 0.0435,
        "rate_percent": 4.35,
        "source": "Static (fallback)",
        "fetched_at": datetime.now().isoformat(),
        "is_live": False
    }


async def fetch_thai_rate() -> dict:
    """
    Thai Government Bond rate
    Note: No direct Yahoo Finance ticker for Thai Gov Bond
    Using BOT policy rate as proxy (updated manually or from BOT API)
    """
    # BOT Policy Rate as of Dec 2024: 2.25%
    # Source: https://www.bot.or.th/en/monetary-policy/policy-rate.html
    return {
        "key": "thai",
        "name": "Thai Government Bond 1Y (BOT Policy Rate)",
        "symbol": "TH1Y",
        "rate": 0.0225,
        "rate_percent": 2.25,
        "source": "BOT Policy Rate (manual)",
        "fetched_at": datetime.now().isoformat(),
        "is_live": False,
        "note": "Based on BOT policy rate. Update manually from bot.or.th"
    }


@router.get("/risk-free")
async def get_risk_free_rates():
    """
    Get current risk-free rates for portfolio analysis

    Returns US Treasury Bill (live from Yahoo Finance) and Thai Gov Bond rates
    Rates are cached for 1 hour to minimize API calls
    """
    global _rates_cache

    now = datetime.now()

    # Check cache
    if _rates_cache:
        cache_time = _rates_cache.get("_cached_at")
        if cache_time and (now - cache_time) < _cache_duration:
            return {
                "rates": [_rates_cache["thai"], _rates_cache["us"]],
                "cached": True,
                "cache_expires_at": (cache_time + _cache_duration).isoformat()
            }

    # Fetch fresh rates
    us_rate = await fetch_us_treasury_rate()
    thai_rate = await fetch_thai_rate()

    # Update cache
    _rates_cache = {
        "us": us_rate,
        "thai": thai_rate,
        "_cached_at": now
    }

    return {
        "rates": [thai_rate, us_rate],  # Thai first (default)
        "cached": False,
        "cache_expires_at": (now + _cache_duration).isoformat()
    }


@router.get("/risk-free/{rate_key}")
async def get_specific_rate(rate_key: str):
    """Get a specific risk-free rate by key (us or thai)"""
    rates_response = await get_risk_free_rates()

    for rate in rates_response["rates"]:
        if rate["key"] == rate_key:
            return rate

    return {"error": f"Rate key '{rate_key}' not found. Use 'us' or 'thai'."}


@router.post("/risk-free/refresh")
async def refresh_rates():
    """Force refresh rates (clear cache)"""
    global _rates_cache
    _rates_cache = {}

    return await get_risk_free_rates()
