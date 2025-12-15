"""
Performance Metrics API Routes
Sharpe, Treynor, Alpha, Beta, Information Ratio
"""

from datetime import date, timedelta
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from database import db
from config import config

router = APIRouter()


# ========================================
# Response Models
# ========================================

class PerformanceMetrics(BaseModel):
    """Complete performance metrics"""
    portfolio_id: UUID
    period_start: date
    period_end: date

    # Returns
    total_return: float
    annualized_return: float
    benchmark_return: Optional[float] = None
    active_return: Optional[float] = None

    # Risk
    volatility: float
    downside_deviation: Optional[float] = None
    max_drawdown: Optional[float] = None

    # Risk-Adjusted
    sharpe_ratio: float
    sortino_ratio: Optional[float] = None
    treynor_ratio: Optional[float] = None
    calmar_ratio: Optional[float] = None
    information_ratio: Optional[float] = None
    jensens_alpha: Optional[float] = None

    # Beta & Correlation
    beta: Optional[float] = None
    correlation_to_benchmark: Optional[float] = None
    tracking_error: Optional[float] = None

    # Risk Decomposition
    systematic_risk: Optional[float] = None
    idiosyncratic_risk: Optional[float] = None
    r_squared: Optional[float] = None


class SharpeRatioResponse(BaseModel):
    """Sharpe ratio response"""
    portfolio_id: UUID
    sharpe_ratio: float
    excess_return: float
    volatility: float
    risk_free_rate: float
    period_days: int


class BetaResponse(BaseModel):
    """Beta calculation response"""
    portfolio_id: UUID
    beta: float
    alpha: float
    r_squared: float
    benchmark_symbol: str
    period_days: int


# ========================================
# Metrics Endpoints
# ========================================

@router.get("/{portfolio_id}", response_model=PerformanceMetrics)
async def get_all_metrics(
    portfolio_id: UUID,
    lookback_days: int = Query(252, le=1000)
):
    """Get all performance metrics for a portfolio"""
    import numpy as np

    # Get portfolio
    portfolio = await db.fetchrow(
        "SELECT benchmark_symbol, risk_free_rate FROM portfolios WHERE portfolio_id = $1",
        portfolio_id
    )
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    rf = float(portfolio["risk_free_rate"])
    benchmark = portfolio["benchmark_symbol"]

    # Get holdings
    holdings = await db.fetch(
        "SELECT asset_id, weight FROM portfolio_holdings WHERE portfolio_id = $1",
        portfolio_id
    )

    if not holdings:
        raise HTTPException(status_code=400, detail="Portfolio has no holdings")

    end_date = date.today()
    start_date = end_date - timedelta(days=lookback_days)

    # Calculate portfolio returns
    portfolio_returns = []

    for day_offset in range(lookback_days):
        current_date = end_date - timedelta(days=day_offset)
        prev_date = current_date - timedelta(days=1)

        daily_return = 0
        valid_weights = 0

        for h in holdings:
            prices = await db.fetch(
                """
                SELECT date, close_price FROM historical_prices
                WHERE asset_id = $1 AND date IN ($2, $3)
                ORDER BY date
                """,
                h["asset_id"], prev_date, current_date
            )
            if len(prices) == 2:
                # Convert Decimal to float for numpy
                p1 = float(prices[1]["close_price"])
                p0 = float(prices[0]["close_price"])
                weight = float(h["weight"])
                ret = np.log(p1 / p0)
                daily_return += weight * ret
                valid_weights += weight

        if valid_weights > 0:
            portfolio_returns.append(daily_return)

    if len(portfolio_returns) < 30:
        raise HTTPException(status_code=400, detail="Insufficient data for metrics calculation")

    returns_arr = np.array(portfolio_returns[::-1])  # Chronological order

    # Basic metrics
    total_return = float(np.exp(np.sum(returns_arr)) - 1)
    annualized_return = float(np.mean(returns_arr) * 252)
    volatility = float(np.std(returns_arr, ddof=1) * np.sqrt(252))

    # Sharpe ratio
    sharpe = (annualized_return - rf) / volatility if volatility > 0 else 0

    # Sortino ratio (using downside deviation)
    negative_returns = returns_arr[returns_arr < 0]
    downside_dev = float(np.std(negative_returns, ddof=1) * np.sqrt(252)) if len(negative_returns) > 0 else 0
    sortino = (annualized_return - rf) / downside_dev if downside_dev > 0 else None

    # Max drawdown
    cumulative = np.cumsum(returns_arr)
    running_max = np.maximum.accumulate(cumulative)
    drawdowns = cumulative - running_max
    max_drawdown = float(np.min(drawdowns))

    # Calmar ratio
    calmar = annualized_return / abs(max_drawdown) if max_drawdown != 0 else None

    return PerformanceMetrics(
        portfolio_id=portfolio_id,
        period_start=start_date,
        period_end=end_date,
        total_return=total_return,
        annualized_return=annualized_return,
        volatility=volatility,
        downside_deviation=downside_dev,
        max_drawdown=max_drawdown,
        sharpe_ratio=sharpe,
        sortino_ratio=sortino,
        calmar_ratio=calmar
    )


@router.get("/{portfolio_id}/sharpe", response_model=SharpeRatioResponse)
async def get_sharpe_ratio(
    portfolio_id: UUID,
    lookback_days: int = Query(252, le=1000),
    risk_free_rate: Optional[float] = None
):
    """
    Calculate Sharpe Ratio

    Formula: SR = (Rp - Rf) / σp
    """
    import numpy as np

    portfolio = await db.fetchrow(
        "SELECT risk_free_rate FROM portfolios WHERE portfolio_id = $1",
        portfolio_id
    )
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    rf = risk_free_rate or float(portfolio["risk_free_rate"])

    holdings = await db.fetch(
        "SELECT asset_id, weight FROM portfolio_holdings WHERE portfolio_id = $1",
        portfolio_id
    )

    end_date = date.today()
    start_date = end_date - timedelta(days=lookback_days)

    # Calculate weighted returns
    all_returns = []
    for h in holdings:
        prices = await db.fetch(
            """
            SELECT close_price FROM historical_prices
            WHERE asset_id = $1 AND date BETWEEN $2 AND $3
            ORDER BY date
            """,
            h["asset_id"], start_date, end_date
        )
        if len(prices) > 1:
            prices_arr = np.array([float(p["close_price"]) for p in prices])
            returns = np.log(prices_arr[1:] / prices_arr[:-1]) * h["weight"]
            all_returns.append(returns)

    if not all_returns:
        raise HTTPException(status_code=400, detail="No price data available")

    # Sum weighted returns
    min_len = min(len(r) for r in all_returns)
    portfolio_returns = sum(r[-min_len:] for r in all_returns)

    mean_return = float(np.mean(portfolio_returns) * 252)
    volatility = float(np.std(portfolio_returns, ddof=1) * np.sqrt(252))
    excess_return = mean_return - rf
    sharpe = excess_return / volatility if volatility > 0 else 0

    return SharpeRatioResponse(
        portfolio_id=portfolio_id,
        sharpe_ratio=float(sharpe),
        excess_return=float(excess_return),
        volatility=volatility,
        risk_free_rate=rf,
        period_days=lookback_days
    )


@router.get("/{portfolio_id}/beta", response_model=BetaResponse)
async def get_beta(
    portfolio_id: UUID,
    lookback_days: int = Query(252, le=1000)
):
    """
    Calculate Portfolio Beta and Alpha

    Beta = Cov(Rp, Rm) / Var(Rm)
    Alpha = Rp - [Rf + β(Rm - Rf)]
    """
    import numpy as np

    portfolio = await db.fetchrow(
        "SELECT benchmark_symbol, risk_free_rate FROM portfolios WHERE portfolio_id = $1",
        portfolio_id
    )
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    benchmark_symbol = portfolio["benchmark_symbol"]
    rf = float(portfolio["risk_free_rate"])

    # Get benchmark asset
    benchmark_asset = await db.fetchrow(
        "SELECT asset_id FROM assets WHERE symbol = $1",
        benchmark_symbol
    )
    if not benchmark_asset:
        raise HTTPException(status_code=400, detail=f"Benchmark {benchmark_symbol} not found in assets")

    end_date = date.today()
    start_date = end_date - timedelta(days=lookback_days)

    # Get benchmark returns
    benchmark_prices = await db.fetch(
        """
        SELECT close_price FROM historical_prices
        WHERE asset_id = $1 AND date BETWEEN $2 AND $3
        ORDER BY date
        """,
        benchmark_asset["asset_id"], start_date, end_date
    )

    if len(benchmark_prices) < 30:
        raise HTTPException(status_code=400, detail="Insufficient benchmark data")

    benchmark_arr = np.array([float(p["close_price"]) for p in benchmark_prices])
    benchmark_returns = np.log(benchmark_arr[1:] / benchmark_arr[:-1])

    # Get portfolio returns
    holdings = await db.fetch(
        "SELECT asset_id, weight FROM portfolio_holdings WHERE portfolio_id = $1",
        portfolio_id
    )

    portfolio_returns = np.zeros(len(benchmark_returns))
    for h in holdings:
        prices = await db.fetch(
            """
            SELECT close_price FROM historical_prices
            WHERE asset_id = $1 AND date BETWEEN $2 AND $3
            ORDER BY date
            """,
            h["asset_id"], start_date, end_date
        )
        if len(prices) > 1:
            prices_arr = np.array([float(p["close_price"]) for p in prices])
            returns = np.log(prices_arr[1:] / prices_arr[:-1])
            # Align lengths
            min_len = min(len(returns), len(portfolio_returns))
            portfolio_returns[-min_len:] += returns[-min_len:] * h["weight"]

    # Calculate beta
    covariance = np.cov(portfolio_returns, benchmark_returns)[0, 1]
    benchmark_var = np.var(benchmark_returns, ddof=1)
    beta = covariance / benchmark_var if benchmark_var > 0 else 0

    # Calculate alpha (Jensen's Alpha)
    portfolio_ann_return = float(np.mean(portfolio_returns) * 252)
    benchmark_ann_return = float(np.mean(benchmark_returns) * 252)
    alpha = portfolio_ann_return - (rf + beta * (benchmark_ann_return - rf))

    # R-squared
    correlation = np.corrcoef(portfolio_returns, benchmark_returns)[0, 1]
    r_squared = correlation ** 2

    return BetaResponse(
        portfolio_id=portfolio_id,
        beta=float(beta),
        alpha=float(alpha),
        r_squared=float(r_squared),
        benchmark_symbol=benchmark_symbol,
        period_days=lookback_days
    )


@router.get("/{portfolio_id}/alpha")
async def get_jensens_alpha(
    portfolio_id: UUID,
    lookback_days: int = Query(252, le=1000)
):
    """
    Calculate Jensen's Alpha

    α = Rp - [Rf + β(Rm - Rf)]
    """
    beta_response = await get_beta(portfolio_id, lookback_days)

    return {
        "portfolio_id": portfolio_id,
        "jensens_alpha": beta_response.alpha,
        "interpretation": "positive" if beta_response.alpha > 0 else "negative",
        "beta": beta_response.beta,
        "benchmark_symbol": beta_response.benchmark_symbol
    }
