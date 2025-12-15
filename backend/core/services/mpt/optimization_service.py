"""
Portfolio Optimization Service
Modern Portfolio Theory - Mean-Variance Optimization
"""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import List, Dict, Optional, Tuple
from uuid import UUID

import numpy as np
from scipy.optimize import minimize

from config import config


@dataclass
class OptimizationResult:
    """Result of portfolio optimization"""
    weights: Dict[UUID, float]
    expected_return: float
    volatility: float
    sharpe_ratio: float
    optimization_type: str
    constraints: dict
    success: bool
    message: str = ""


class OptimizationService:
    """
    Portfolio Optimization using Modern Portfolio Theory

    Supports:
    - Maximum Sharpe Ratio
    - Minimum Volatility
    - Target Return
    - Maximum Return for given risk
    """

    def __init__(self, price_repository):
        """
        Initialize with price repository

        Args:
            price_repository: PriceRepository instance
        """
        self.price_repo = price_repository
        self.trading_days = config.TRADING_DAYS_PER_YEAR

    async def get_returns_matrix(
        self,
        asset_ids: List[UUID],
        start_date: date = None,
        end_date: date = None
    ) -> Tuple[np.ndarray, List[date]]:
        """
        Get aligned returns matrix for multiple assets

        Args:
            asset_ids: List of asset UUIDs
            start_date: Start date
            end_date: End date

        Returns:
            Tuple of (returns_matrix, dates)
            Matrix shape: (n_dates, n_assets)
        """
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365)

        # Get prices for all assets
        all_prices = await self.price_repo.get_multi_asset_prices(
            asset_ids, start_date, end_date
        )

        # Find common dates
        date_sets = [set(d for d, _ in prices) for prices in all_prices.values()]
        if not date_sets:
            return np.array([]), []

        common_dates = sorted(set.intersection(*date_sets))

        if len(common_dates) < 2:
            return np.array([]), []

        # Build price matrix
        n_assets = len(asset_ids)
        n_dates = len(common_dates)
        price_matrix = np.zeros((n_dates, n_assets))

        for i, asset_id in enumerate(asset_ids):
            price_dict = {d: p for d, p in all_prices[asset_id]}
            for j, dt in enumerate(common_dates):
                price_matrix[j, i] = price_dict[dt]

        # Calculate returns
        returns_matrix = np.diff(price_matrix, axis=0) / price_matrix[:-1]

        return returns_matrix, common_dates[1:]

    def calculate_portfolio_stats(
        self,
        weights: np.ndarray,
        mean_returns: np.ndarray,
        cov_matrix: np.ndarray,
        risk_free_rate: float = None
    ) -> Tuple[float, float, float]:
        """
        Calculate portfolio expected return, volatility, and Sharpe ratio

        Args:
            weights: Portfolio weights
            mean_returns: Mean returns for each asset
            cov_matrix: Covariance matrix
            risk_free_rate: Risk-free rate (annualized)

        Returns:
            Tuple of (expected_return, volatility, sharpe_ratio)
        """
        if risk_free_rate is None:
            risk_free_rate = config.DEFAULT_RISK_FREE_RATE

        # Annualized expected return
        expected_return = np.sum(mean_returns * weights) * self.trading_days

        # Annualized volatility
        portfolio_variance = np.dot(weights.T, np.dot(cov_matrix, weights))
        volatility = np.sqrt(portfolio_variance * self.trading_days)

        # Sharpe ratio
        sharpe_ratio = (expected_return - risk_free_rate) / volatility if volatility > 0 else 0

        return expected_return, volatility, sharpe_ratio

    async def optimize_max_sharpe(
        self,
        asset_ids: List[UUID],
        risk_free_rate: float = None,
        start_date: date = None,
        end_date: date = None,
        constraints: dict = None
    ) -> OptimizationResult:
        """
        Find portfolio with maximum Sharpe ratio

        Args:
            asset_ids: List of asset UUIDs
            risk_free_rate: Risk-free rate
            start_date: Start date for returns calculation
            end_date: End date
            constraints: Optional constraints dict with min_weight, max_weight per asset

        Returns:
            OptimizationResult
        """
        if risk_free_rate is None:
            risk_free_rate = config.DEFAULT_RISK_FREE_RATE

        # Get returns
        returns_matrix, _ = await self.get_returns_matrix(asset_ids, start_date, end_date)

        if returns_matrix.size == 0:
            return OptimizationResult(
                weights={},
                expected_return=0,
                volatility=0,
                sharpe_ratio=0,
                optimization_type="max_sharpe",
                constraints=constraints or {},
                success=False,
                message="Insufficient data for optimization"
            )

        mean_returns = np.mean(returns_matrix, axis=0)
        cov_matrix = np.cov(returns_matrix.T)

        n_assets = len(asset_ids)

        # Objective: negative Sharpe ratio (to minimize)
        def neg_sharpe(weights):
            ret, vol, _ = self.calculate_portfolio_stats(
                weights, mean_returns, cov_matrix, risk_free_rate
            )
            return -(ret - risk_free_rate) / vol if vol > 0 else 0

        # Constraints
        cons = [
            {'type': 'eq', 'fun': lambda x: np.sum(x) - 1}  # Weights sum to 1
        ]

        # Bounds
        if constraints:
            bounds = tuple(
                (constraints.get(str(aid), {}).get('min', 0),
                 constraints.get(str(aid), {}).get('max', 1))
                for aid in asset_ids
            )
        else:
            bounds = tuple((0, 1) for _ in range(n_assets))

        # Initial guess: equal weights
        init_weights = np.array([1/n_assets] * n_assets)

        # Optimize
        result = minimize(
            neg_sharpe,
            init_weights,
            method='SLSQP',
            bounds=bounds,
            constraints=cons,
            options={'maxiter': config.OPTIMIZATION_MAX_ITERATIONS}
        )

        if result.success:
            optimal_weights = result.x
            exp_ret, vol, sharpe = self.calculate_portfolio_stats(
                optimal_weights, mean_returns, cov_matrix, risk_free_rate
            )

            return OptimizationResult(
                weights={aid: float(w) for aid, w in zip(asset_ids, optimal_weights)},
                expected_return=exp_ret,
                volatility=vol,
                sharpe_ratio=sharpe,
                optimization_type="max_sharpe",
                constraints=constraints or {},
                success=True
            )
        else:
            return OptimizationResult(
                weights={},
                expected_return=0,
                volatility=0,
                sharpe_ratio=0,
                optimization_type="max_sharpe",
                constraints=constraints or {},
                success=False,
                message=result.message
            )

    async def optimize_min_volatility(
        self,
        asset_ids: List[UUID],
        start_date: date = None,
        end_date: date = None,
        constraints: dict = None
    ) -> OptimizationResult:
        """Find minimum volatility portfolio"""
        returns_matrix, _ = await self.get_returns_matrix(asset_ids, start_date, end_date)

        if returns_matrix.size == 0:
            return OptimizationResult(
                weights={},
                expected_return=0,
                volatility=0,
                sharpe_ratio=0,
                optimization_type="min_volatility",
                constraints=constraints or {},
                success=False,
                message="Insufficient data"
            )

        mean_returns = np.mean(returns_matrix, axis=0)
        cov_matrix = np.cov(returns_matrix.T)
        n_assets = len(asset_ids)

        # Objective: portfolio variance
        def portfolio_volatility(weights):
            return np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)) * self.trading_days)

        cons = [{'type': 'eq', 'fun': lambda x: np.sum(x) - 1}]

        if constraints:
            bounds = tuple(
                (constraints.get(str(aid), {}).get('min', 0),
                 constraints.get(str(aid), {}).get('max', 1))
                for aid in asset_ids
            )
        else:
            bounds = tuple((0, 1) for _ in range(n_assets))

        init_weights = np.array([1/n_assets] * n_assets)

        result = minimize(
            portfolio_volatility,
            init_weights,
            method='SLSQP',
            bounds=bounds,
            constraints=cons
        )

        if result.success:
            optimal_weights = result.x
            exp_ret, vol, sharpe = self.calculate_portfolio_stats(
                optimal_weights, mean_returns, cov_matrix
            )

            return OptimizationResult(
                weights={aid: float(w) for aid, w in zip(asset_ids, optimal_weights)},
                expected_return=exp_ret,
                volatility=vol,
                sharpe_ratio=sharpe,
                optimization_type="min_volatility",
                constraints=constraints or {},
                success=True
            )
        else:
            return OptimizationResult(
                weights={},
                expected_return=0,
                volatility=0,
                sharpe_ratio=0,
                optimization_type="min_volatility",
                constraints=constraints or {},
                success=False,
                message=result.message
            )

    async def optimize_target_return(
        self,
        asset_ids: List[UUID],
        target_return: float,
        start_date: date = None,
        end_date: date = None,
        constraints: dict = None
    ) -> OptimizationResult:
        """Find minimum volatility portfolio for target return"""
        returns_matrix, _ = await self.get_returns_matrix(asset_ids, start_date, end_date)

        if returns_matrix.size == 0:
            return OptimizationResult(
                weights={},
                expected_return=0,
                volatility=0,
                sharpe_ratio=0,
                optimization_type="target_return",
                constraints=constraints or {},
                success=False,
                message="Insufficient data"
            )

        mean_returns = np.mean(returns_matrix, axis=0)
        cov_matrix = np.cov(returns_matrix.T)
        n_assets = len(asset_ids)

        def portfolio_volatility(weights):
            return np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)) * self.trading_days)

        def portfolio_return(weights):
            return np.sum(mean_returns * weights) * self.trading_days

        cons = [
            {'type': 'eq', 'fun': lambda x: np.sum(x) - 1},
            {'type': 'eq', 'fun': lambda x: portfolio_return(x) - target_return}
        ]

        if constraints:
            bounds = tuple(
                (constraints.get(str(aid), {}).get('min', 0),
                 constraints.get(str(aid), {}).get('max', 1))
                for aid in asset_ids
            )
        else:
            bounds = tuple((0, 1) for _ in range(n_assets))

        init_weights = np.array([1/n_assets] * n_assets)

        result = minimize(
            portfolio_volatility,
            init_weights,
            method='SLSQP',
            bounds=bounds,
            constraints=cons
        )

        if result.success:
            optimal_weights = result.x
            exp_ret, vol, sharpe = self.calculate_portfolio_stats(
                optimal_weights, mean_returns, cov_matrix
            )

            return OptimizationResult(
                weights={aid: float(w) for aid, w in zip(asset_ids, optimal_weights)},
                expected_return=exp_ret,
                volatility=vol,
                sharpe_ratio=sharpe,
                optimization_type="target_return",
                constraints={"target_return": target_return, **(constraints or {})},
                success=True
            )
        else:
            return OptimizationResult(
                weights={},
                expected_return=0,
                volatility=0,
                sharpe_ratio=0,
                optimization_type="target_return",
                constraints={"target_return": target_return, **(constraints or {})},
                success=False,
                message=result.message
            )

    async def calculate_correlation_matrix(
        self,
        asset_ids: List[UUID],
        start_date: date = None,
        end_date: date = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Calculate correlation and covariance matrices

        Returns:
            Tuple of (correlation_matrix, covariance_matrix)
        """
        returns_matrix, _ = await self.get_returns_matrix(asset_ids, start_date, end_date)

        if returns_matrix.size == 0:
            n = len(asset_ids)
            return np.eye(n), np.eye(n)

        correlation = np.corrcoef(returns_matrix.T)
        covariance = np.cov(returns_matrix.T)

        return correlation, covariance
