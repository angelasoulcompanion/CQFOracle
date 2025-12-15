"""
Efficient Frontier Service
Generate efficient frontier for portfolio optimization
"""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import List, Dict, Optional
from uuid import UUID

import numpy as np
from scipy.optimize import minimize

from config import config


@dataclass
class FrontierPoint:
    """Single point on the efficient frontier"""
    return_value: float
    risk_value: float
    sharpe_ratio: float
    weights: Dict[UUID, float]
    point_type: str  # 'frontier', 'max_sharpe', 'min_vol'


@dataclass
class EfficientFrontierResult:
    """Result of efficient frontier calculation"""
    points: List[FrontierPoint]
    max_sharpe_point: FrontierPoint
    min_volatility_point: FrontierPoint
    asset_ids: List[UUID]
    risk_free_rate: float
    period_start: date
    period_end: date


class EfficientFrontierService:
    """
    Service for calculating the efficient frontier

    The efficient frontier represents the set of optimal portfolios
    that offer the highest expected return for a given level of risk.
    """

    def __init__(self, price_repository):
        """
        Initialize with price repository

        Args:
            price_repository: PriceRepository instance
        """
        self.price_repo = price_repository
        self.trading_days = config.TRADING_DAYS_PER_YEAR

    async def generate_frontier(
        self,
        asset_ids: List[UUID],
        num_points: int = 50,
        risk_free_rate: float = None,
        start_date: date = None,
        end_date: date = None,
        include_random: bool = True,
        num_random: int = 1000
    ) -> EfficientFrontierResult:
        """
        Generate efficient frontier

        Args:
            asset_ids: List of asset UUIDs
            num_points: Number of points on the frontier
            risk_free_rate: Risk-free rate for Sharpe calculation
            start_date: Start date for returns
            end_date: End date for returns
            include_random: Include random portfolios for visualization
            num_random: Number of random portfolios

        Returns:
            EfficientFrontierResult
        """
        if risk_free_rate is None:
            risk_free_rate = config.DEFAULT_RISK_FREE_RATE

        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365)

        # Get returns data
        returns_matrix, dates = await self._get_returns_matrix(
            asset_ids, start_date, end_date
        )

        if returns_matrix.size == 0:
            empty_point = FrontierPoint(0, 0, 0, {}, "empty")
            return EfficientFrontierResult(
                points=[],
                max_sharpe_point=empty_point,
                min_volatility_point=empty_point,
                asset_ids=asset_ids,
                risk_free_rate=risk_free_rate,
                period_start=start_date,
                period_end=end_date
            )

        mean_returns = np.mean(returns_matrix, axis=0)
        cov_matrix = np.cov(returns_matrix.T)
        n_assets = len(asset_ids)

        # Find min volatility portfolio
        min_vol_weights, min_vol_ret, min_vol_risk = self._optimize_min_volatility(
            mean_returns, cov_matrix, n_assets
        )

        # Find max return portfolio (100% in best asset)
        max_ret_idx = np.argmax(mean_returns)
        max_ret = mean_returns[max_ret_idx] * self.trading_days

        # Generate frontier points
        frontier_points = []
        target_returns = np.linspace(min_vol_ret, max_ret * 0.95, num_points)

        for target in target_returns:
            weights, ret, risk = self._optimize_for_return(
                target, mean_returns, cov_matrix, n_assets
            )
            if weights is not None:
                sharpe = (ret - risk_free_rate) / risk if risk > 0 else 0
                frontier_points.append(FrontierPoint(
                    return_value=ret,
                    risk_value=risk,
                    sharpe_ratio=sharpe,
                    weights={aid: float(w) for aid, w in zip(asset_ids, weights)},
                    point_type='frontier'
                ))

        # Find max Sharpe portfolio
        max_sharpe_weights, max_sharpe_ret, max_sharpe_risk = self._optimize_max_sharpe(
            mean_returns, cov_matrix, n_assets, risk_free_rate
        )

        # Create special points
        min_vol_sharpe = (min_vol_ret - risk_free_rate) / min_vol_risk if min_vol_risk > 0 else 0
        min_vol_point = FrontierPoint(
            return_value=min_vol_ret,
            risk_value=min_vol_risk,
            sharpe_ratio=min_vol_sharpe,
            weights={aid: float(w) for aid, w in zip(asset_ids, min_vol_weights)},
            point_type='min_volatility'
        )

        max_sharpe_sharpe = (max_sharpe_ret - risk_free_rate) / max_sharpe_risk if max_sharpe_risk > 0 else 0
        max_sharpe_point = FrontierPoint(
            return_value=max_sharpe_ret,
            risk_value=max_sharpe_risk,
            sharpe_ratio=max_sharpe_sharpe,
            weights={aid: float(w) for aid, w in zip(asset_ids, max_sharpe_weights)},
            point_type='max_sharpe'
        )

        # Add random portfolios if requested
        if include_random:
            random_points = self._generate_random_portfolios(
                asset_ids, mean_returns, cov_matrix, n_assets,
                num_random, risk_free_rate
            )
            frontier_points.extend(random_points)

        return EfficientFrontierResult(
            points=frontier_points,
            max_sharpe_point=max_sharpe_point,
            min_volatility_point=min_vol_point,
            asset_ids=asset_ids,
            risk_free_rate=risk_free_rate,
            period_start=start_date,
            period_end=end_date
        )

    async def _get_returns_matrix(
        self,
        asset_ids: List[UUID],
        start_date: date,
        end_date: date
    ) -> tuple:
        """Get aligned returns matrix"""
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

        returns_matrix = np.diff(price_matrix, axis=0) / price_matrix[:-1]
        return returns_matrix, common_dates[1:]

    def _optimize_min_volatility(
        self,
        mean_returns: np.ndarray,
        cov_matrix: np.ndarray,
        n_assets: int
    ) -> tuple:
        """Find minimum volatility portfolio"""
        def volatility(weights):
            return np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)) * self.trading_days)

        cons = [{'type': 'eq', 'fun': lambda x: np.sum(x) - 1}]
        bounds = tuple((0, 1) for _ in range(n_assets))
        init = np.array([1/n_assets] * n_assets)

        result = minimize(volatility, init, method='SLSQP', bounds=bounds, constraints=cons)

        if result.success:
            weights = result.x
            ret = np.sum(mean_returns * weights) * self.trading_days
            risk = volatility(weights)
            return weights, ret, risk

        return init, 0, 0

    def _optimize_max_sharpe(
        self,
        mean_returns: np.ndarray,
        cov_matrix: np.ndarray,
        n_assets: int,
        risk_free_rate: float
    ) -> tuple:
        """Find maximum Sharpe ratio portfolio"""
        def neg_sharpe(weights):
            ret = np.sum(mean_returns * weights) * self.trading_days
            vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)) * self.trading_days)
            return -(ret - risk_free_rate) / vol if vol > 0 else 0

        cons = [{'type': 'eq', 'fun': lambda x: np.sum(x) - 1}]
        bounds = tuple((0, 1) for _ in range(n_assets))
        init = np.array([1/n_assets] * n_assets)

        result = minimize(neg_sharpe, init, method='SLSQP', bounds=bounds, constraints=cons)

        if result.success:
            weights = result.x
            ret = np.sum(mean_returns * weights) * self.trading_days
            risk = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)) * self.trading_days)
            return weights, ret, risk

        return init, 0, 0

    def _optimize_for_return(
        self,
        target_return: float,
        mean_returns: np.ndarray,
        cov_matrix: np.ndarray,
        n_assets: int
    ) -> tuple:
        """Find minimum volatility portfolio for target return"""
        def volatility(weights):
            return np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)) * self.trading_days)

        def port_return(weights):
            return np.sum(mean_returns * weights) * self.trading_days

        cons = [
            {'type': 'eq', 'fun': lambda x: np.sum(x) - 1},
            {'type': 'eq', 'fun': lambda x: port_return(x) - target_return}
        ]
        bounds = tuple((0, 1) for _ in range(n_assets))
        init = np.array([1/n_assets] * n_assets)

        result = minimize(volatility, init, method='SLSQP', bounds=bounds, constraints=cons)

        if result.success:
            weights = result.x
            ret = port_return(weights)
            risk = volatility(weights)
            return weights, ret, risk

        return None, 0, 0

    def _generate_random_portfolios(
        self,
        asset_ids: List[UUID],
        mean_returns: np.ndarray,
        cov_matrix: np.ndarray,
        n_assets: int,
        num_portfolios: int,
        risk_free_rate: float
    ) -> List[FrontierPoint]:
        """Generate random portfolios for visualization"""
        points = []

        for _ in range(num_portfolios):
            # Generate random weights that sum to 1
            weights = np.random.random(n_assets)
            weights /= np.sum(weights)

            ret = np.sum(mean_returns * weights) * self.trading_days
            risk = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)) * self.trading_days)
            sharpe = (ret - risk_free_rate) / risk if risk > 0 else 0

            points.append(FrontierPoint(
                return_value=ret,
                risk_value=risk,
                sharpe_ratio=sharpe,
                weights={aid: float(w) for aid, w in zip(asset_ids, weights)},
                point_type='random'
            ))

        return points

    async def get_capital_market_line(
        self,
        max_sharpe_point: FrontierPoint,
        risk_free_rate: float,
        max_risk: float = None
    ) -> List[tuple]:
        """
        Calculate Capital Market Line (CML)

        The CML represents the risk-return tradeoff for efficient portfolios
        that combine the risk-free asset with the market portfolio.

        Args:
            max_sharpe_point: Maximum Sharpe ratio portfolio
            risk_free_rate: Risk-free rate
            max_risk: Maximum risk level to plot

        Returns:
            List of (risk, return) tuples
        """
        if max_risk is None:
            max_risk = max_sharpe_point.risk_value * 2

        # CML: Return = Rf + (Sharpe * Risk)
        risks = np.linspace(0, max_risk, 50)
        returns = risk_free_rate + max_sharpe_point.sharpe_ratio * risks

        return [(float(r), float(ret)) for r, ret in zip(risks, returns)]
