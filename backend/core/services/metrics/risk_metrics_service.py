"""
Risk Metrics Service
Calculate risk-adjusted performance metrics
"""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import List, Dict, Optional, Tuple
from uuid import UUID

import numpy as np
from scipy import stats

from config import config


@dataclass
class RiskMetrics:
    """Comprehensive risk metrics result"""
    # Volatility
    volatility: float             # Annualized volatility
    downside_deviation: float     # Downside volatility

    # Drawdown
    max_drawdown: float
    max_drawdown_duration: int    # In days
    current_drawdown: float

    # Risk-Adjusted Returns
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    treynor_ratio: float          # Requires beta

    # Other metrics
    skewness: float
    kurtosis: float
    var_95: float                 # Value at Risk 95%
    var_99: float                 # Value at Risk 99%

    period_start: date
    period_end: date


@dataclass
class DrawdownPeriod:
    """Information about a drawdown period"""
    start_date: date
    end_date: date
    trough_date: date
    drawdown: float
    recovery_date: Optional[date]
    duration_days: int


class RiskMetricsService:
    """
    Risk Metrics Calculation Service

    Calculates:
    - Volatility (standard and downside)
    - Sharpe, Sortino, Calmar, Treynor ratios
    - Maximum drawdown analysis
    - VaR and CVaR
    - Distribution statistics (skewness, kurtosis)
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

    async def calculate_asset_metrics(
        self,
        asset_id: UUID,
        risk_free_rate: float = None,
        start_date: date = None,
        end_date: date = None
    ) -> RiskMetrics:
        """
        Calculate risk metrics for a single asset

        Args:
            asset_id: Asset UUID
            risk_free_rate: Annual risk-free rate
            start_date: Start date
            end_date: End date

        Returns:
            RiskMetrics
        """
        if risk_free_rate is None:
            risk_free_rate = config.DEFAULT_RISK_FREE_RATE

        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365)

        # Get price data
        prices = await self.price_repo.get_close_prices(asset_id, start_date, end_date)

        if len(prices) < 2:
            return self._empty_metrics(start_date, end_date)

        dates = [p[0] for p in prices]
        price_array = np.array([p[1] for p in prices])
        returns = np.diff(price_array) / price_array[:-1]

        return self._calculate_metrics(
            returns, price_array, dates,
            risk_free_rate, start_date, end_date
        )

    async def calculate_portfolio_metrics(
        self,
        portfolio_id: UUID,
        risk_free_rate: float = None,
        benchmark_asset_id: UUID = None,
        start_date: date = None,
        end_date: date = None
    ) -> RiskMetrics:
        """
        Calculate risk metrics for a portfolio

        Args:
            portfolio_id: Portfolio UUID
            risk_free_rate: Annual risk-free rate
            benchmark_asset_id: Benchmark for Treynor ratio
            start_date: Start date
            end_date: End date

        Returns:
            RiskMetrics
        """
        if risk_free_rate is None:
            risk_free_rate = config.DEFAULT_RISK_FREE_RATE

        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365)

        portfolio = await self.portfolio_repo.get_with_holdings(portfolio_id)
        if not portfolio or not portfolio.get("holdings"):
            return self._empty_metrics(start_date, end_date)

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
            return self._empty_metrics(start_date, end_date)

        common_dates = sorted(set.intersection(*date_sets))

        if len(common_dates) < 2:
            return self._empty_metrics(start_date, end_date)

        # Build portfolio values
        n_dates = len(common_dates)
        portfolio_values = np.zeros(n_dates)

        for asset_id in asset_ids:
            if asset_id not in all_prices or not all_prices[asset_id]:
                continue

            price_dict = {d: p for d, p in all_prices[asset_id]}
            weight = weights[asset_id]

            first_price = price_dict.get(common_dates[0], 1)
            for i, dt in enumerate(common_dates):
                price = price_dict.get(dt, first_price)
                portfolio_values[i] += weight * (price / first_price)

        returns = np.diff(portfolio_values) / portfolio_values[:-1]

        # Calculate beta if benchmark provided
        beta = 1.0
        if benchmark_asset_id:
            bench_prices = await self.price_repo.get_close_prices(
                benchmark_asset_id, start_date, end_date
            )
            bench_dict = {d: p for d, p in bench_prices}
            aligned_bench = [bench_dict.get(d, 1) for d in common_dates if d in bench_dict]

            if len(aligned_bench) == len(portfolio_values):
                bench_returns = np.diff(aligned_bench) / np.array(aligned_bench[:-1])
                if len(bench_returns) == len(returns):
                    cov = np.cov(returns, bench_returns)[0, 1]
                    bench_var = np.var(bench_returns)
                    beta = cov / bench_var if bench_var > 0 else 1.0

        metrics = self._calculate_metrics(
            returns, portfolio_values, common_dates,
            risk_free_rate, start_date, end_date, beta
        )

        return metrics

    def _calculate_metrics(
        self,
        returns: np.ndarray,
        values: np.ndarray,
        dates: List[date],
        risk_free_rate: float,
        start_date: date,
        end_date: date,
        beta: float = 1.0
    ) -> RiskMetrics:
        """Calculate all risk metrics from returns array"""
        if len(returns) == 0:
            return self._empty_metrics(start_date, end_date)

        # Volatility
        volatility = np.std(returns) * np.sqrt(self.trading_days)

        # Downside deviation (returns below 0)
        negative_returns = returns[returns < 0]
        downside_deviation = np.std(negative_returns) * np.sqrt(self.trading_days) if len(negative_returns) > 0 else 0

        # Drawdown analysis
        max_dd, dd_duration, current_dd = self._calculate_drawdown(values)

        # Total and annualized return
        total_return = (values[-1] / values[0]) - 1
        n_days = len(returns)
        annualized_return = (1 + total_return) ** (self.trading_days / n_days) - 1

        # Daily risk-free rate
        daily_rf = risk_free_rate / self.trading_days

        # Sharpe Ratio
        excess_returns = returns - daily_rf
        sharpe = (np.mean(excess_returns) / np.std(excess_returns)) * np.sqrt(self.trading_days) if np.std(excess_returns) > 0 else 0

        # Sortino Ratio
        downside_returns = excess_returns[excess_returns < 0]
        downside_std = np.std(downside_returns) if len(downside_returns) > 0 else 0.0001
        sortino = (np.mean(excess_returns) / downside_std) * np.sqrt(self.trading_days) if downside_std > 0 else 0

        # Calmar Ratio (annualized return / max drawdown)
        calmar = annualized_return / abs(max_dd) if max_dd != 0 else 0

        # Treynor Ratio (excess return / beta)
        treynor = (annualized_return - risk_free_rate) / beta if beta != 0 else 0

        # Distribution statistics
        skewness = float(stats.skew(returns)) if len(returns) > 2 else 0
        kurtosis = float(stats.kurtosis(returns)) if len(returns) > 3 else 0

        # VaR
        var_95 = np.percentile(returns, 5)
        var_99 = np.percentile(returns, 1)

        return RiskMetrics(
            volatility=volatility,
            downside_deviation=downside_deviation,
            max_drawdown=max_dd,
            max_drawdown_duration=dd_duration,
            current_drawdown=current_dd,
            sharpe_ratio=sharpe,
            sortino_ratio=sortino,
            calmar_ratio=calmar,
            treynor_ratio=treynor,
            skewness=skewness,
            kurtosis=kurtosis,
            var_95=var_95,
            var_99=var_99,
            period_start=dates[0] if dates else start_date,
            period_end=dates[-1] if dates else end_date
        )

    def _calculate_drawdown(self, values: np.ndarray) -> Tuple[float, int, float]:
        """
        Calculate drawdown metrics

        Returns:
            Tuple of (max_drawdown, max_duration, current_drawdown)
        """
        if len(values) == 0:
            return 0, 0, 0

        # Running maximum
        running_max = np.maximum.accumulate(values)

        # Drawdown series
        drawdowns = (values - running_max) / running_max

        # Maximum drawdown
        max_drawdown = np.min(drawdowns)

        # Current drawdown
        current_drawdown = drawdowns[-1]

        # Calculate duration of max drawdown
        # Find periods where drawdown is occurring
        in_drawdown = drawdowns < 0
        max_duration = 0
        current_duration = 0

        for dd in in_drawdown:
            if dd:
                current_duration += 1
                max_duration = max(max_duration, current_duration)
            else:
                current_duration = 0

        return max_drawdown, max_duration, current_drawdown

    async def get_drawdown_periods(
        self,
        asset_id: UUID,
        threshold: float = -0.05,
        start_date: date = None,
        end_date: date = None
    ) -> List[DrawdownPeriod]:
        """
        Get all drawdown periods exceeding threshold

        Args:
            asset_id: Asset UUID
            threshold: Minimum drawdown to report (negative value)
            start_date: Start date
            end_date: End date

        Returns:
            List of DrawdownPeriod objects
        """
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365*3)

        prices = await self.price_repo.get_close_prices(asset_id, start_date, end_date)

        if len(prices) < 2:
            return []

        dates = [p[0] for p in prices]
        values = np.array([p[1] for p in prices])

        # Running maximum and drawdowns
        running_max = np.maximum.accumulate(values)
        drawdowns = (values - running_max) / running_max

        # Find drawdown periods
        periods = []
        in_drawdown = False
        start_idx = 0
        trough_idx = 0
        trough_dd = 0

        for i, dd in enumerate(drawdowns):
            if dd < threshold and not in_drawdown:
                # Start of new drawdown
                in_drawdown = True
                start_idx = i - 1 if i > 0 else 0
                trough_idx = i
                trough_dd = dd
            elif in_drawdown:
                if dd < trough_dd:
                    # New trough
                    trough_idx = i
                    trough_dd = dd
                elif dd >= 0:
                    # Recovery
                    periods.append(DrawdownPeriod(
                        start_date=dates[start_idx],
                        end_date=dates[i],
                        trough_date=dates[trough_idx],
                        drawdown=trough_dd,
                        recovery_date=dates[i],
                        duration_days=(dates[i] - dates[start_idx]).days
                    ))
                    in_drawdown = False

        # Handle ongoing drawdown
        if in_drawdown:
            periods.append(DrawdownPeriod(
                start_date=dates[start_idx],
                end_date=dates[-1],
                trough_date=dates[trough_idx],
                drawdown=trough_dd,
                recovery_date=None,
                duration_days=(dates[-1] - dates[start_idx]).days
            ))

        return periods

    async def calculate_rolling_volatility(
        self,
        asset_id: UUID,
        window: int = 20,
        start_date: date = None,
        end_date: date = None
    ) -> List[Tuple[date, float]]:
        """
        Calculate rolling volatility

        Args:
            asset_id: Asset UUID
            window: Rolling window in days
            start_date: Start date
            end_date: End date

        Returns:
            List of (date, annualized_volatility) tuples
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
        returns = np.diff(price_array) / price_array[:-1]

        rolling_vol = []
        for i in range(window, len(returns) + 1):
            vol = np.std(returns[i-window:i]) * np.sqrt(self.trading_days)
            rolling_vol.append((dates[i], vol))

        return rolling_vol

    def _empty_metrics(self, start_date: date, end_date: date) -> RiskMetrics:
        """Return empty metrics when calculation fails"""
        return RiskMetrics(
            volatility=0, downside_deviation=0,
            max_drawdown=0, max_drawdown_duration=0, current_drawdown=0,
            sharpe_ratio=0, sortino_ratio=0, calmar_ratio=0, treynor_ratio=0,
            skewness=0, kurtosis=0, var_95=0, var_99=0,
            period_start=start_date, period_end=end_date
        )
