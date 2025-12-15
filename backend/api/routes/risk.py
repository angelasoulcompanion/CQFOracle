"""
Risk Management API Routes
VaR, CVaR, Risk Decomposition
"""

from datetime import date, timedelta
from typing import Optional, Dict, List
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from database import db
from config import config

router = APIRouter()


# ========================================
# Response Models
# ========================================

class VaRResponse(BaseModel):
    """Value at Risk response"""
    portfolio_id: UUID
    var_value: float
    var_percent: float
    cvar_value: Optional[float] = None
    cvar_percent: Optional[float] = None
    confidence_level: float
    holding_period: int
    method: str
    portfolio_value: Optional[float] = None


class RiskDecompositionResponse(BaseModel):
    """Risk decomposition response"""
    portfolio_id: UUID
    total_risk: float
    systematic_risk: float
    idiosyncratic_risk: float
    r_squared: float
    beta: float
    benchmark_volatility: float


class ComponentVaRResponse(BaseModel):
    """Component VaR by asset"""
    portfolio_id: UUID
    total_var: float
    component_var: Dict[str, float]
    marginal_var: Dict[str, float]
    percent_contribution: Dict[str, float]


# ========================================
# VaR Endpoints
# ========================================

@router.get("/{portfolio_id}/var", response_model=VaRResponse)
async def calculate_var(
    portfolio_id: UUID,
    confidence_level: float = Query(0.95, ge=0.9, le=0.99),
    holding_period: int = Query(1, ge=1, le=30),
    method: str = Query("historical", description="historical or parametric"),
    lookback_days: int = Query(252, le=1000)
):
    """
    Calculate Value at Risk (VaR) and Conditional VaR (CVaR)

    Methods:
    - historical: Historical simulation VaR
    - parametric: Variance-covariance (delta-normal) VaR
    """
    import numpy as np
    from scipy.stats import norm

    holdings = await db.fetch(
        "SELECT asset_id, weight, market_value FROM portfolio_holdings WHERE portfolio_id = $1",
        portfolio_id
    )

    if not holdings:
        raise HTTPException(status_code=400, detail="Portfolio has no holdings")

    end_date = date.today()
    start_date = end_date - timedelta(days=lookback_days)

    # Get portfolio returns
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
            weight = float(h["weight"])
            returns = np.log(prices_arr[1:] / prices_arr[:-1]) * weight
            all_returns.append(returns)

    if not all_returns:
        raise HTTPException(status_code=400, detail="No price data available")

    min_len = min(len(r) for r in all_returns)
    portfolio_returns = sum(r[-min_len:] for r in all_returns)

    # Adjust for holding period
    if holding_period > 1:
        portfolio_returns = portfolio_returns * np.sqrt(holding_period)

    # Calculate portfolio value
    portfolio_value = sum(h["market_value"] or 0 for h in holdings)
    if portfolio_value == 0:
        portfolio_value = 1000000  # Default assumption

    if method == "historical":
        # Historical VaR
        var_percent = float(np.percentile(portfolio_returns, (1 - confidence_level) * 100))
        var_value = abs(var_percent * portfolio_value)

        # CVaR (Expected Shortfall)
        threshold = np.percentile(portfolio_returns, (1 - confidence_level) * 100)
        cvar_returns = portfolio_returns[portfolio_returns <= threshold]
        cvar_percent = float(np.mean(cvar_returns)) if len(cvar_returns) > 0 else var_percent
        cvar_value = abs(cvar_percent * portfolio_value)

    else:  # parametric
        mean_return = np.mean(portfolio_returns)
        std_return = np.std(portfolio_returns, ddof=1)

        # Z-score for confidence level
        z_score = norm.ppf(1 - confidence_level)

        var_percent = float(mean_return + z_score * std_return)
        var_value = abs(var_percent * portfolio_value)

        # Parametric CVaR
        cvar_z = norm.pdf(norm.ppf(1 - confidence_level)) / (1 - confidence_level)
        cvar_percent = float(mean_return - cvar_z * std_return)
        cvar_value = abs(cvar_percent * portfolio_value)

    # Save to database
    await db.execute(
        """
        INSERT INTO var_calculations
        (portfolio_id, calc_date, method, confidence_level, holding_period, var_value, var_percent, cvar_value, cvar_percent, portfolio_value)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
        """,
        portfolio_id, date.today(), method, confidence_level, holding_period,
        var_value, abs(var_percent), cvar_value, abs(cvar_percent), portfolio_value
    )

    return VaRResponse(
        portfolio_id=portfolio_id,
        var_value=var_value,
        var_percent=abs(var_percent),
        cvar_value=cvar_value,
        cvar_percent=abs(cvar_percent),
        confidence_level=confidence_level,
        holding_period=holding_period,
        method=method,
        portfolio_value=portfolio_value
    )


@router.get("/{portfolio_id}/decomposition", response_model=RiskDecompositionResponse)
async def get_risk_decomposition(
    portfolio_id: UUID,
    lookback_days: int = Query(252, le=1000)
):
    """
    Decompose portfolio risk into systematic and idiosyncratic components

    Total Risk = Systematic Risk + Idiosyncratic Risk
    Systematic Risk = β² × σ_m²
    R² = Systematic / Total
    """
    import numpy as np

    portfolio = await db.fetchrow(
        "SELECT benchmark_symbol FROM portfolios WHERE portfolio_id = $1",
        portfolio_id
    )
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    benchmark_symbol = portfolio["benchmark_symbol"]

    # Get benchmark
    benchmark_asset = await db.fetchrow(
        "SELECT asset_id FROM assets WHERE symbol = $1",
        benchmark_symbol
    )
    if not benchmark_asset:
        raise HTTPException(status_code=400, detail=f"Benchmark {benchmark_symbol} not found")

    end_date = date.today()
    start_date = end_date - timedelta(days=lookback_days)

    # Benchmark returns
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

    # Portfolio returns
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
            weight = float(h["weight"])
            returns = np.log(prices_arr[1:] / prices_arr[:-1])
            min_len = min(len(returns), len(portfolio_returns))
            portfolio_returns[-min_len:] += returns[-min_len:] * weight

    # Calculate metrics
    covariance = np.cov(portfolio_returns, benchmark_returns)[0, 1]
    benchmark_var = np.var(benchmark_returns, ddof=1)
    portfolio_var = np.var(portfolio_returns, ddof=1)

    beta = covariance / benchmark_var if benchmark_var > 0 else 0

    # Annualize
    total_risk = float(np.sqrt(portfolio_var * 252))
    benchmark_volatility = float(np.sqrt(benchmark_var * 252))

    systematic_var = (beta ** 2) * benchmark_var
    idiosyncratic_var = portfolio_var - systematic_var

    systematic_risk = float(np.sqrt(systematic_var * 252))
    idiosyncratic_risk = float(np.sqrt(max(0, idiosyncratic_var) * 252))

    r_squared = systematic_var / portfolio_var if portfolio_var > 0 else 0

    return RiskDecompositionResponse(
        portfolio_id=portfolio_id,
        total_risk=total_risk,
        systematic_risk=systematic_risk,
        idiosyncratic_risk=idiosyncratic_risk,
        r_squared=float(r_squared),
        beta=float(beta),
        benchmark_volatility=benchmark_volatility
    )


@router.get("/{portfolio_id}/component-var", response_model=ComponentVaRResponse)
async def get_component_var(
    portfolio_id: UUID,
    confidence_level: float = Query(0.95, ge=0.9, le=0.99),
    lookback_days: int = Query(252, le=1000)
):
    """
    Calculate Component VaR and Marginal VaR for each asset

    Component VaR shows how much each asset contributes to total VaR
    Marginal VaR shows the change in VaR per unit change in weight
    """
    import numpy as np
    from scipy.stats import norm

    holdings = await db.fetch(
        """
        SELECT h.asset_id, h.weight, a.symbol
        FROM portfolio_holdings h
        JOIN assets a ON h.asset_id = a.asset_id
        WHERE h.portfolio_id = $1
        """,
        portfolio_id
    )

    if len(holdings) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 assets")

    symbols = [h["symbol"] for h in holdings]
    weights = np.array([float(h["weight"]) for h in holdings])

    end_date = date.today()
    start_date = end_date - timedelta(days=lookback_days)

    # Get returns for each asset
    returns_list = []
    for h in holdings:
        prices = await db.fetch(
            """
            SELECT close_price FROM historical_prices
            WHERE asset_id = $1 AND date BETWEEN $2 AND $3
            ORDER BY date
            """,
            h["asset_id"], start_date, end_date
        )
        prices_arr = np.array([float(p["close_price"]) for p in prices])
        returns = np.log(prices_arr[1:] / prices_arr[:-1])
        returns_list.append(returns)

    min_len = min(len(r) for r in returns_list)
    returns_matrix = np.array([r[-min_len:] for r in returns_list])

    # Covariance matrix (annualized)
    cov_matrix = np.cov(returns_matrix) * 252

    # Portfolio variance
    portfolio_var = weights.T @ cov_matrix @ weights
    portfolio_vol = np.sqrt(portfolio_var)

    # Z-score
    z_score = norm.ppf(confidence_level)

    # Total VaR (as % of portfolio)
    total_var = z_score * portfolio_vol

    # Marginal VaR = ∂VaR/∂w_i = z × (Σw)_i / σ_p
    marginal_var_vec = z_score * (cov_matrix @ weights) / portfolio_vol

    # Component VaR = w_i × Marginal VaR_i
    component_var_vec = weights * marginal_var_vec

    # Percent contribution
    percent_contribution = component_var_vec / total_var

    component_var = {symbols[i]: float(component_var_vec[i]) for i in range(len(symbols))}
    marginal_var = {symbols[i]: float(marginal_var_vec[i]) for i in range(len(symbols))}
    percent_contrib = {symbols[i]: float(percent_contribution[i]) for i in range(len(symbols))}

    return ComponentVaRResponse(
        portfolio_id=portfolio_id,
        total_var=float(total_var),
        component_var=component_var,
        marginal_var=marginal_var,
        percent_contribution=percent_contrib
    )
