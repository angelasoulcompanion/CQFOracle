"""
Returns Calculation Service
Performance measurement for portfolios and assets
"""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import List, Dict, Optional, Tuple
from uuid import UUID

import numpy as np

from config import config


@dataclass
class ReturnsResult:
    """Returns calculation result"""
    total_return: float
    annualized_return: float
    cumulative_returns: List[Tuple[date, float]]
    daily_returns: List[Tuple[date, float]]
    period_start: date
    period_end: date
    trading_days: int


@dataclass
class BenchmarkComparison:
    """Portfolio vs benchmark comparison"""
    portfolio_return: float
    benchmark_return: float
    alpha: float  # Excess return
    tracking_error: float
    information_ratio: float
    beta: float
    correlation: float


class ReturnsService:
    """
    Returns Calculation Service

    Calculates various return metrics for portfolios:
    - Total return
    - Annualized return
    - Cumulative returns
    - Alpha and beta vs benchmark
    """

    def __init__(self, price_repository, portfolio_repository):
        """
        Initialize with repositories

        Args:
            price_repository: PriceRepository instance
            portfolio_repository: PortfolioRepository instance
        """
        self.price_repo = price_repository
        self.portfolio_repo = portfolio_repository
        self.trading_days = config.TRADING_DAYS_PER_YEAR

    async def calculate_asset_returns(
        self,
        asset_id: UUID,
        start_date: date = None,
        end_date: date = None
    ) -> ReturnsResult:
        """
        Calculate returns for a single asset

        Args:
            asset_id: Asset UUID
            start_date: Start date
            end_date: End date

        Returns:
            ReturnsResult
        """
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365)

        prices = await self.price_repo.get_close_prices(asset_id, start_date, end_date)

        if len(prices) < 2:
            return self._empty_returns_result(start_date, end_date)

        dates = [p[0] for p in prices]
        price_array = np.array([p[1] for p in prices])

        # Daily returns
        daily_returns = np.diff(price_array) / price_array[:-1]
        daily_returns_list = list(zip(dates[1:], daily_returns.tolist()))

        # Cumulative returns
        cumulative = np.cumprod(1 + daily_returns) - 1
        cumulative_list = list(zip(dates[1:], cumulative.tolist()))

        # Total return
        total_return = (price_array[-1] / price_array[0]) - 1

        # Annualized return
        n_days = len(daily_returns)
        annualized_return = (1 + total_return) ** (self.trading_days / n_days) - 1

        return ReturnsResult(
            total_return=total_return,
            annualized_return=annualized_return,
            cumulative_returns=cumulative_list,
            daily_returns=daily_returns_list,
            period_start=dates[0],
            period_end=dates[-1],
            trading_days=n_days
        )

    async def calculate_portfolio_returns(
        self,
        portfolio_id: UUID,
        start_date: date = None,
        end_date: date = None
    ) -> ReturnsResult:
        """
        Calculate weighted returns for a portfolio

        Args:
            portfolio_id: Portfolio UUID
            start_date: Start date
            end_date: End date

        Returns:
            ReturnsResult
        """
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365)

        portfolio = await self.portfolio_repo.get_with_holdings(portfolio_id)
        if not portfolio or not portfolio.get("holdings"):
            return self._empty_returns_result(start_date, end_date)

        holdings = portfolio["holdings"]
        weights = {h["asset_id"]: float(h["weight"]) for h in holdings}
        asset_ids = list(weights.keys())

        # Get prices for all assets
        all_prices = await self.price_repo.get_multi_asset_prices(
            asset_ids, start_date, end_date
        )

        # Find common dates
        date_sets = [set(d for d, _ in prices) for prices in all_prices.values() if prices]
        if not date_sets:
            return self._empty_returns_result(start_date, end_date)

        common_dates = sorted(set.intersection(*date_sets))

        if len(common_dates) < 2:
            return self._empty_returns_result(start_date, end_date)

        # Build price matrix and calculate portfolio value
        n_dates = len(common_dates)
        portfolio_values = np.zeros(n_dates)

        for asset_id in asset_ids:
            if asset_id not in all_prices or not all_prices[asset_id]:
                continue

            price_dict = {d: p for d, p in all_prices[asset_id]}
            weight = weights[asset_id]

            # Normalize to get index values
            first_price = price_dict.get(common_dates[0], 1)
            for i, dt in enumerate(common_dates):
                price = price_dict.get(dt, first_price)
                portfolio_values[i] += weight * (price / first_price)

        # Daily returns
        daily_returns = np.diff(portfolio_values) / portfolio_values[:-1]
        daily_returns_list = list(zip(common_dates[1:], daily_returns.tolist()))

        # Cumulative returns
        cumulative = np.cumprod(1 + daily_returns) - 1
        cumulative_list = list(zip(common_dates[1:], cumulative.tolist()))

        # Total return
        total_return = (portfolio_values[-1] / portfolio_values[0]) - 1

        # Annualized return
        n_days = len(daily_returns)
        annualized_return = (1 + total_return) ** (self.trading_days / n_days) - 1

        return ReturnsResult(
            total_return=total_return,
            annualized_return=annualized_return,
            cumulative_returns=cumulative_list,
            daily_returns=daily_returns_list,
            period_start=common_dates[0],
            period_end=common_dates[-1],
            trading_days=n_days
        )

    async def compare_to_benchmark(
        self,
        portfolio_id: UUID,
        benchmark_asset_id: UUID,
        start_date: date = None,
        end_date: date = None
    ) -> BenchmarkComparison:
        """
        Compare portfolio returns to a benchmark

        Args:
            portfolio_id: Portfolio UUID
            benchmark_asset_id: Benchmark asset UUID
            start_date: Start date
            end_date: End date

        Returns:
            BenchmarkComparison
        """
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365)

        # Get portfolio returns
        portfolio_returns = await self.calculate_portfolio_returns(
            portfolio_id, start_date, end_date
        )

        # Get benchmark returns
        benchmark_returns = await self.calculate_asset_returns(
            benchmark_asset_id, start_date, end_date
        )

        if not portfolio_returns.daily_returns or not benchmark_returns.daily_returns:
            return BenchmarkComparison(
                portfolio_return=0, benchmark_return=0,
                alpha=0, tracking_error=0, information_ratio=0,
                beta=0, correlation=0
            )

        # Align returns
        port_dict = {d: r for d, r in portfolio_returns.daily_returns}
        bench_dict = {d: r for d, r in benchmark_returns.daily_returns}
        common_dates = sorted(set(port_dict.keys()) & set(bench_dict.keys()))

        if len(common_dates) < 2:
            return BenchmarkComparison(
                portfolio_return=portfolio_returns.annualized_return,
                benchmark_return=benchmark_returns.annualized_return,
                alpha=0, tracking_error=0, information_ratio=0,
                beta=0, correlation=0
            )

        port_ret = np.array([port_dict[d] for d in common_dates])
        bench_ret = np.array([bench_dict[d] for d in common_dates])

        # Alpha (excess return)
        alpha = portfolio_returns.annualized_return - benchmark_returns.annualized_return

        # Tracking error
        excess_returns = port_ret - bench_ret
        tracking_error = np.std(excess_returns) * np.sqrt(self.trading_days)

        # Information ratio
        information_ratio = alpha / tracking_error if tracking_error > 0 else 0

        # Beta
        covariance = np.cov(port_ret, bench_ret)[0, 1]
        bench_variance = np.var(bench_ret)
        beta = covariance / bench_variance if bench_variance > 0 else 1

        # Correlation
        correlation = np.corrcoef(port_ret, bench_ret)[0, 1]

        return BenchmarkComparison(
            portfolio_return=portfolio_returns.annualized_return,
            benchmark_return=benchmark_returns.annualized_return,
            alpha=alpha,
            tracking_error=tracking_error,
            information_ratio=information_ratio,
            beta=beta,
            correlation=correlation
        )

    async def calculate_rolling_returns(
        self,
        asset_id: UUID,
        window: int = 20,
        start_date: date = None,
        end_date: date = None
    ) -> List[Tuple[date, float]]:
        """
        Calculate rolling returns

        Args:
            asset_id: Asset UUID
            window: Rolling window size in days
            start_date: Start date
            end_date: End date

        Returns:
            List of (date, rolling_return) tuples
        """
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365)

        prices = await self.price_repo.get_close_prices(asset_id, start_date, end_date)

        if len(prices) < window + 1:
            return []

        dates = [p[0] for p in prices]
        price_array = np.array([p[1] for p in prices])

        rolling_returns = []
        for i in range(window, len(price_array)):
            ret = (price_array[i] / price_array[i - window]) - 1
            rolling_returns.append((dates[i], ret))

        return rolling_returns

    def _empty_returns_result(self, start_date: date, end_date: date) -> ReturnsResult:
        """Return empty result when calculation fails"""
        return ReturnsResult(
            total_return=0,
            annualized_return=0,
            cumulative_returns=[],
            daily_returns=[],
            period_start=start_date,
            period_end=end_date,
            trading_days=0
        )
