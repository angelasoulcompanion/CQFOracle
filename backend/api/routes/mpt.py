"""
Modern Portfolio Theory API Routes
Efficient frontier, optimization, correlation
"""

import json
from datetime import date, timedelta, datetime
from typing import List, Optional, Dict
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from database import db
from config import config
from api.routes.rates import fetch_us_treasury_rate, fetch_thai_rate

router = APIRouter()


async def get_risk_free_rate(rate_key: str) -> tuple[float, str]:
    """Get risk-free rate by key (fetches live for US, static for Thai)"""
    if rate_key == "us":
        rate_data = await fetch_us_treasury_rate()
    else:  # default to thai
        rate_data = await fetch_thai_rate()

    rf = rate_data["rate"]
    rf_source = f"{rate_data['name']} ({rate_data['symbol']})"
    if rate_data.get("is_live"):
        rf_source += " - Live"

    return rf, rf_source


# ========================================
# Price Data Fetcher (Auto-fetch from Yahoo)
# ========================================

async def ensure_price_data(asset_id: UUID, symbol: str, min_days: int = 252) -> int:
    """
    Ensure we have sufficient price data for an asset.
    Auto-fetch from Yahoo Finance if needed.
    Returns the number of available price records.
    """
    # Check existing data
    end_date = date.today()
    start_date = end_date - timedelta(days=min_days + 30)  # Extra buffer

    existing = await db.fetchval(
        """
        SELECT COUNT(*) FROM historical_prices
        WHERE asset_id = $1 AND date BETWEEN $2 AND $3
        """,
        asset_id, start_date, end_date
    )

    if existing >= min_days * 0.7:  # Have at least 70% of requested days
        return existing

    # Need to fetch from Yahoo Finance
    try:
        import yfinance as yf

        ticker = yf.Ticker(symbol)
        hist = ticker.history(start=start_date, end=end_date)

        if hist.empty:
            return existing  # Return whatever we have

        # Insert prices
        inserted = 0
        for idx, row in hist.iterrows():
            try:
                await db.execute(
                    """
                    INSERT INTO historical_prices
                    (asset_id, date, open_price, high_price, low_price, close_price, adj_close, volume)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    ON CONFLICT (asset_id, date) DO UPDATE SET
                        close_price = EXCLUDED.close_price,
                        adj_close = EXCLUDED.adj_close,
                        fetched_at = NOW()
                    """,
                    asset_id,
                    idx.date(),
                    float(row["Open"]),
                    float(row["High"]),
                    float(row["Low"]),
                    float(row["Close"]),
                    float(row["Close"]),
                    int(row["Volume"])
                )
                inserted += 1
            except Exception:
                continue

        return existing + inserted

    except ImportError:
        return existing
    except Exception as e:
        print(f"Failed to fetch prices for {symbol}: {e}")
        return existing


async def get_returns_matrix(asset_ids: List[UUID], symbols: List[str], lookback_days: int = 252):
    """
    Get aligned returns matrix for multiple assets.
    Auto-fetches missing price data from Yahoo Finance.
    """
    import numpy as np

    end_date = date.today()
    start_date = end_date - timedelta(days=lookback_days)

    returns_data = []
    valid_assets = []
    valid_symbols = []

    for i, asset_id in enumerate(asset_ids):
        symbol = symbols[i]

        # Ensure we have price data (auto-fetch if needed)
        await ensure_price_data(asset_id, symbol, lookback_days)

        # Get prices
        prices = await db.fetch(
            """
            SELECT date, close_price FROM historical_prices
            WHERE asset_id = $1 AND date BETWEEN $2 AND $3
            ORDER BY date
            """,
            asset_id, start_date, end_date
        )

        if len(prices) < 30:
            print(f"Skipping {symbol}: only {len(prices)} price records")
            continue

        # Convert Decimal to float for numpy calculations
        prices_arr = np.array([float(p["close_price"]) for p in prices])
        returns = np.log(prices_arr[1:] / prices_arr[:-1])
        returns_data.append(returns)
        valid_assets.append(asset_id)
        valid_symbols.append(symbol)

    if len(returns_data) < 2:
        raise HTTPException(
            status_code=400,
            detail="Insufficient price data. Make sure assets have valid Yahoo Finance symbols (e.g., AAPL, GULF.BK)"
        )

    # Align returns to minimum length
    min_len = min(len(r) for r in returns_data)
    returns_matrix = np.array([r[-min_len:] for r in returns_data])

    return returns_matrix, valid_symbols


# ========================================
# Request/Response Models
# ========================================

class OptimizationRequest(BaseModel):
    """Request for portfolio optimization"""
    optimization_type: str = Field(
        ...,
        description="Type: max_sharpe, min_variance, target_return, target_risk"
    )
    target_return: Optional[float] = Field(None, description="Target return for target_return optimization")
    target_risk: Optional[float] = Field(None, description="Target risk for target_risk optimization")
    risk_free_rate_key: str = Field("thai", description="Risk-free rate key: 'thai' or 'us'")
    constraints: Optional[Dict] = Field(None, description="Weight constraints")
    lookback_days: int = Field(252, description="Days of history for calculation")


class OptimizationResult(BaseModel):
    """Optimization result"""
    optimization_type: str
    expected_return: float
    expected_volatility: float
    sharpe_ratio: float
    optimal_weights: Dict[str, float]
    risk_free_rate: float
    risk_free_rate_source: str


class EfficientFrontierPoint(BaseModel):
    """Point on efficient frontier"""
    return_value: float
    risk_value: float
    sharpe_ratio: float
    weights: Dict[str, float]
    point_type: str = "frontier"


class EfficientFrontierResponse(BaseModel):
    """Complete efficient frontier response"""
    portfolio_id: UUID
    frontier_points: List[EfficientFrontierPoint]
    gmvp: EfficientFrontierPoint
    tangency_portfolio: EfficientFrontierPoint
    cml_slope: float
    risk_free_rate: float
    asset_symbols: List[str]


class CorrelationMatrixResponse(BaseModel):
    """Correlation matrix response"""
    portfolio_id: UUID
    asset_symbols: List[str]
    correlation_matrix: List[List[float]]
    covariance_matrix: List[List[float]]
    period_start: date
    period_end: date


class CurrentMetricsResponse(BaseModel):
    """Current portfolio metrics based on existing weights"""
    portfolio_id: UUID
    portfolio_name: str
    expected_return: float
    expected_volatility: float
    sharpe_ratio: float
    current_weights: Dict[str, float]
    risk_free_rate: float
    risk_free_rate_source: str
    data_period_days: int
    assets_with_data: int
    total_assets: int


# ========================================
# Current Portfolio Metrics
# ========================================

@router.get("/{portfolio_id}/current-metrics", response_model=CurrentMetricsResponse)
async def get_current_metrics(
    portfolio_id: UUID,
    lookback_days: int = Query(252, le=1000),
    risk_free_rate_key: str = Query("thai", description="Risk-free rate: 'thai' or 'us'")
):
    """
    Calculate portfolio metrics using CURRENT weights.
    Auto-fetches price data from Yahoo Finance if needed.

    Returns expected return, volatility, and Sharpe ratio based on existing portfolio weights.
    """
    import numpy as np

    # Get portfolio info
    portfolio = await db.fetchrow(
        "SELECT portfolio_id, name FROM portfolios WHERE portfolio_id = $1",
        portfolio_id
    )
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    # Get holdings with weights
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
        raise HTTPException(
            status_code=400,
            detail="Portfolio must have at least 2 assets for analysis"
        )

    total_assets = len(holdings)
    asset_ids = [h["asset_id"] for h in holdings]
    symbols = [h["symbol"] for h in holdings]
    # Convert Decimal weights to float
    weights = [float(h["weight"]) for h in holdings]

    # Get returns matrix (auto-fetches from Yahoo Finance if needed)
    returns_matrix, valid_symbols = await get_returns_matrix(
        asset_ids, symbols, lookback_days
    )

    # Create weight vector for valid assets only
    valid_weights = []
    current_weights_dict = {}
    for i, symbol in enumerate(symbols):
        if symbol in valid_symbols:
            valid_weights.append(weights[i])
            current_weights_dict[symbol] = float(weights[i])

    # Normalize weights if they don't sum to 1
    weight_sum = sum(valid_weights)
    if weight_sum > 0:
        valid_weights = [float(w) / weight_sum for w in valid_weights]
        current_weights_dict = {k: float(v) / weight_sum for k, v in current_weights_dict.items()}

    weights_arr = np.array(valid_weights)
    n_assets = len(valid_symbols)

    # Calculate metrics
    mean_returns = np.mean(returns_matrix, axis=1) * 252  # Annualized
    cov_matrix = np.cov(returns_matrix) * 252  # Annualized

    # Portfolio metrics with current weights
    exp_return = float(np.sum(weights_arr * mean_returns))
    exp_vol = float(np.sqrt(weights_arr.T @ cov_matrix @ weights_arr))

    # Get risk-free rate (live from Yahoo for US, static for Thai)
    rf, rf_source = await get_risk_free_rate(risk_free_rate_key)
    sharpe = (exp_return - rf) / exp_vol if exp_vol > 0 else 0

    return CurrentMetricsResponse(
        portfolio_id=portfolio_id,
        portfolio_name=portfolio["name"],
        expected_return=exp_return,
        expected_volatility=exp_vol,
        sharpe_ratio=sharpe,
        current_weights=current_weights_dict,
        risk_free_rate=rf,
        risk_free_rate_source=rf_source,
        data_period_days=lookback_days,
        assets_with_data=n_assets,
        total_assets=total_assets
    )


# ========================================
# Optimization Endpoints
# ========================================

@router.post("/{portfolio_id}/optimize", response_model=OptimizationResult)
async def optimize_portfolio(portfolio_id: UUID, request: OptimizationRequest):
    """
    Optimize portfolio weights

    Optimization types:
    - max_sharpe: Maximize Sharpe ratio (tangency portfolio)
    - min_variance: Minimize variance (GMVP)
    - target_return: Minimize risk for target return
    - target_risk: Maximize return for target risk

    NOTE: Automatically fetches price data from Yahoo Finance if not available.
    """
    import numpy as np
    from scipy.optimize import minimize

    # Get holdings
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
        raise HTTPException(
            status_code=400,
            detail="Portfolio must have at least 2 assets for optimization"
        )

    asset_ids = [h["asset_id"] for h in holdings]
    symbols = [h["symbol"] for h in holdings]

    # Get returns matrix (auto-fetches from Yahoo Finance if needed)
    returns_matrix, valid_symbols = await get_returns_matrix(
        asset_ids, symbols, request.lookback_days
    )
    n_assets = len(valid_symbols)

    # Calculate expected returns and covariance
    mean_returns = np.mean(returns_matrix, axis=1) * 252  # Annualized
    cov_matrix = np.cov(returns_matrix) * 252  # Annualized

    # Get risk-free rate (live from Yahoo for US, static for Thai)
    rf, rf_source = await get_risk_free_rate(request.risk_free_rate_key)

    # Optimization functions
    def portfolio_return(weights):
        return np.sum(weights * mean_returns)

    def portfolio_volatility(weights):
        return np.sqrt(weights.T @ cov_matrix @ weights)

    def negative_sharpe(weights):
        ret = portfolio_return(weights)
        vol = portfolio_volatility(weights)
        return -(ret - rf) / vol

    # Constraints
    constraints = [
        {"type": "eq", "fun": lambda w: np.sum(w) - 1}  # Sum to 1
    ]

    if request.optimization_type == "target_return" and request.target_return:
        constraints.append({
            "type": "eq",
            "fun": lambda w: portfolio_return(w) - request.target_return
        })
    elif request.optimization_type == "target_risk" and request.target_risk:
        constraints.append({
            "type": "eq",
            "fun": lambda w: portfolio_volatility(w) - request.target_risk
        })

    # Bounds (no short selling)
    bounds = [(0, 1) for _ in range(n_assets)]

    # Initial weights
    init_weights = np.ones(n_assets) / n_assets

    # Optimize
    if request.optimization_type == "max_sharpe":
        result = minimize(negative_sharpe, init_weights, method="SLSQP",
                         bounds=bounds, constraints=constraints)
    elif request.optimization_type == "min_variance":
        result = minimize(portfolio_volatility, init_weights, method="SLSQP",
                         bounds=bounds, constraints=constraints)
    elif request.optimization_type in ["target_return", "target_risk"]:
        result = minimize(portfolio_volatility, init_weights, method="SLSQP",
                         bounds=bounds, constraints=constraints)
    else:
        raise HTTPException(status_code=400, detail=f"Unknown optimization type: {request.optimization_type}")

    if not result.success:
        raise HTTPException(status_code=400, detail="Optimization failed to converge")

    optimal_weights = result.x
    exp_return = portfolio_return(optimal_weights)
    exp_vol = portfolio_volatility(optimal_weights)
    sharpe = (exp_return - rf) / exp_vol

    # Save result to database
    weights_dict = {valid_symbols[i]: float(optimal_weights[i]) for i in range(n_assets)}

    await db.execute(
        """
        INSERT INTO optimization_results
        (portfolio_id, optimization_type, target_return, risk_free_rate, expected_return, expected_volatility, sharpe_ratio, optimal_weights)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        """,
        portfolio_id, request.optimization_type, request.target_return,
        rf, exp_return, exp_vol, sharpe, json.dumps(weights_dict)
    )

    return OptimizationResult(
        optimization_type=request.optimization_type,
        expected_return=float(exp_return),
        expected_volatility=float(exp_vol),
        sharpe_ratio=float(sharpe),
        optimal_weights=weights_dict,
        risk_free_rate=rf,
        risk_free_rate_source=rf_source
    )


@router.get("/{portfolio_id}/efficient-frontier", response_model=EfficientFrontierResponse)
async def get_efficient_frontier(
    portfolio_id: UUID,
    n_points: int = Query(50, le=100),
    risk_free_rate: Optional[float] = None,
    lookback_days: int = Query(252, le=1000)
):
    """Generate efficient frontier for a portfolio (auto-fetches price data)"""
    import numpy as np
    from scipy.optimize import minimize

    # Get holdings
    holdings = await db.fetch(
        """
        SELECT h.asset_id, a.symbol
        FROM portfolio_holdings h
        JOIN assets a ON h.asset_id = a.asset_id
        WHERE h.portfolio_id = $1
        """,
        portfolio_id
    )

    if len(holdings) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 assets")

    asset_ids = [h["asset_id"] for h in holdings]
    symbols = [h["symbol"] for h in holdings]

    # Get returns matrix (auto-fetches from Yahoo Finance if needed)
    returns_matrix, valid_symbols = await get_returns_matrix(
        asset_ids, symbols, lookback_days
    )
    n_assets = len(valid_symbols)

    mean_returns = np.mean(returns_matrix, axis=1) * 252
    cov_matrix = np.cov(returns_matrix) * 252

    rf = risk_free_rate or config.DEFAULT_RISK_FREE_RATE

    def portfolio_return(w):
        return np.sum(w * mean_returns)

    def portfolio_volatility(w):
        return np.sqrt(w.T @ cov_matrix @ w)

    # Find GMVP
    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    bounds = [(0, 1) for _ in range(n_assets)]
    init_w = np.ones(n_assets) / n_assets

    gmvp_result = minimize(portfolio_volatility, init_w, method="SLSQP",
                           bounds=bounds, constraints=constraints)
    gmvp_weights = gmvp_result.x
    gmvp_ret = portfolio_return(gmvp_weights)
    gmvp_vol = portfolio_volatility(gmvp_weights)

    # Find Tangency
    def neg_sharpe(w):
        return -(portfolio_return(w) - rf) / portfolio_volatility(w)

    tangency_result = minimize(neg_sharpe, init_w, method="SLSQP",
                               bounds=bounds, constraints=constraints)
    tangency_weights = tangency_result.x
    tangency_ret = portfolio_return(tangency_weights)
    tangency_vol = portfolio_volatility(tangency_weights)
    tangency_sharpe = (tangency_ret - rf) / tangency_vol

    # Generate frontier points
    target_returns = np.linspace(gmvp_ret, max(mean_returns) * 1.1, n_points)
    frontier_points = []

    for target_ret in target_returns:
        cons = [
            {"type": "eq", "fun": lambda w: np.sum(w) - 1},
            {"type": "eq", "fun": lambda w, t=target_ret: portfolio_return(w) - t}
        ]
        result = minimize(portfolio_volatility, init_w, method="SLSQP",
                         bounds=bounds, constraints=cons)
        if result.success:
            w = result.x
            vol = portfolio_volatility(w)
            ret = portfolio_return(w)
            sharpe = (ret - rf) / vol if vol > 0 else 0
            frontier_points.append(EfficientFrontierPoint(
                return_value=float(ret),
                risk_value=float(vol),
                sharpe_ratio=float(sharpe),
                weights={valid_symbols[i]: float(w[i]) for i in range(n_assets)},
                point_type="frontier"
            ))

    gmvp = EfficientFrontierPoint(
        return_value=float(gmvp_ret),
        risk_value=float(gmvp_vol),
        sharpe_ratio=float((gmvp_ret - rf) / gmvp_vol),
        weights={valid_symbols[i]: float(gmvp_weights[i]) for i in range(n_assets)},
        point_type="gmvp"
    )

    tangency = EfficientFrontierPoint(
        return_value=float(tangency_ret),
        risk_value=float(tangency_vol),
        sharpe_ratio=float(tangency_sharpe),
        weights={valid_symbols[i]: float(tangency_weights[i]) for i in range(n_assets)},
        point_type="tangency"
    )

    return EfficientFrontierResponse(
        portfolio_id=portfolio_id,
        frontier_points=frontier_points,
        gmvp=gmvp,
        tangency_portfolio=tangency,
        cml_slope=float(tangency_sharpe),
        risk_free_rate=rf,
        asset_symbols=valid_symbols
    )


@router.get("/{portfolio_id}/correlation-matrix", response_model=CorrelationMatrixResponse)
async def get_correlation_matrix(
    portfolio_id: UUID,
    lookback_days: int = Query(252, le=1000)
):
    """Get correlation and covariance matrices for portfolio assets (auto-fetches price data)"""
    import numpy as np

    holdings = await db.fetch(
        """
        SELECT h.asset_id, a.symbol
        FROM portfolio_holdings h
        JOIN assets a ON h.asset_id = a.asset_id
        WHERE h.portfolio_id = $1
        ORDER BY a.symbol
        """,
        portfolio_id
    )

    if len(holdings) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 assets")

    asset_ids = [h["asset_id"] for h in holdings]
    symbols = [h["symbol"] for h in holdings]

    end_date = date.today()
    start_date = end_date - timedelta(days=lookback_days)

    # Get returns matrix (auto-fetches from Yahoo Finance if needed)
    returns_matrix, valid_symbols = await get_returns_matrix(
        asset_ids, symbols, lookback_days
    )

    corr_matrix = np.corrcoef(returns_matrix)
    cov_matrix = np.cov(returns_matrix) * 252  # Annualized

    return CorrelationMatrixResponse(
        portfolio_id=portfolio_id,
        asset_symbols=valid_symbols,
        correlation_matrix=corr_matrix.tolist(),
        covariance_matrix=cov_matrix.tolist(),
        period_start=start_date,
        period_end=end_date
    )
