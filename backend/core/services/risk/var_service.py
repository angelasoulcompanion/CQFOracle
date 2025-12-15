"""
Value at Risk (VaR) Service
Risk measurement using various VaR methodologies
"""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import List, Dict, Optional
from uuid import UUID

import numpy as np
from scipy import stats

from config import config


@dataclass
class VaRResult:
    """Value at Risk calculation result"""
    var_value: float          # VaR in currency units
    var_percent: float        # VaR as percentage
    cvar_value: float         # Conditional VaR (Expected Shortfall)
    cvar_percent: float       # CVaR as percentage
    confidence_level: float
    holding_period: int
    method: str
    portfolio_value: float
    calculation_date: date


@dataclass
class ComponentVaR:
    """Component VaR breakdown by asset"""
    asset_id: UUID
    symbol: str
    weight: float
    marginal_var: float
    component_var: float
    contribution_percent: float


class VaRService:
    """
    Value at Risk Service

    Supports multiple VaR methodologies:
    - Historical Simulation
    - Parametric (Variance-Covariance)
    - Monte Carlo Simulation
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

    async def calculate_historical_var(
        self,
        portfolio_id: UUID,
        confidence_level: float = 0.95,
        holding_period: int = 1,
        lookback_days: int = 252
    ) -> VaRResult:
        """
        Calculate VaR using Historical Simulation

        Uses actual historical returns to estimate potential losses.

        Args:
            portfolio_id: Portfolio UUID
            confidence_level: Confidence level (e.g., 0.95 for 95%)
            holding_period: Holding period in days
            lookback_days: Number of historical days to use

        Returns:
            VaRResult
        """
        # Get portfolio holdings and weights
        portfolio = await self.portfolio_repo.get_with_holdings(portfolio_id)
        if not portfolio or not portfolio.get("holdings"):
            return self._empty_result(confidence_level, holding_period, "historical")

        weights = {h["asset_id"]: float(h["weight"]) for h in portfolio["holdings"]}
        asset_ids = list(weights.keys())

        # Get historical returns
        end_date = date.today()
        start_date = end_date - timedelta(days=lookback_days + 30)

        returns_dict = {}
        for asset_id in asset_ids:
            returns = await self.price_repo.get_returns(asset_id, start_date, end_date)
            if len(returns) > 0:
                returns_dict[asset_id] = returns

        if not returns_dict:
            return self._empty_result(confidence_level, holding_period, "historical")

        # Align returns to common length
        min_len = min(len(r) for r in returns_dict.values())
        aligned_returns = np.array([
            returns_dict[aid][-min_len:] for aid in asset_ids if aid in returns_dict
        ]).T

        # Calculate portfolio returns
        weight_array = np.array([weights[aid] for aid in asset_ids if aid in returns_dict])
        portfolio_returns = np.dot(aligned_returns, weight_array)

        # Scale for holding period
        if holding_period > 1:
            # Rolling sum for multi-day holding period
            scaled_returns = np.array([
                np.sum(portfolio_returns[i:i+holding_period])
                for i in range(len(portfolio_returns) - holding_period + 1)
            ])
        else:
            scaled_returns = portfolio_returns

        # Calculate VaR and CVaR
        var_percentile = np.percentile(scaled_returns, (1 - confidence_level) * 100)
        var_percent = abs(var_percentile)

        # CVaR: average of returns worse than VaR
        cvar_returns = scaled_returns[scaled_returns <= var_percentile]
        cvar_percent = abs(np.mean(cvar_returns)) if len(cvar_returns) > 0 else var_percent

        # Estimate portfolio value
        portfolio_value = portfolio.get("total_value") or 1000000  # Default 1M

        return VaRResult(
            var_value=portfolio_value * var_percent,
            var_percent=var_percent,
            cvar_value=portfolio_value * cvar_percent,
            cvar_percent=cvar_percent,
            confidence_level=confidence_level,
            holding_period=holding_period,
            method="historical",
            portfolio_value=portfolio_value,
            calculation_date=date.today()
        )

    async def calculate_parametric_var(
        self,
        portfolio_id: UUID,
        confidence_level: float = 0.95,
        holding_period: int = 1,
        lookback_days: int = 252
    ) -> VaRResult:
        """
        Calculate VaR using Parametric (Variance-Covariance) method

        Assumes returns are normally distributed.

        Args:
            portfolio_id: Portfolio UUID
            confidence_level: Confidence level
            holding_period: Holding period in days
            lookback_days: Number of historical days

        Returns:
            VaRResult
        """
        portfolio = await self.portfolio_repo.get_with_holdings(portfolio_id)
        if not portfolio or not portfolio.get("holdings"):
            return self._empty_result(confidence_level, holding_period, "parametric")

        weights = {h["asset_id"]: float(h["weight"]) for h in portfolio["holdings"]}
        asset_ids = list(weights.keys())

        end_date = date.today()
        start_date = end_date - timedelta(days=lookback_days + 30)

        # Get returns for all assets
        returns_dict = {}
        for asset_id in asset_ids:
            returns = await self.price_repo.get_returns(asset_id, start_date, end_date)
            if len(returns) > 0:
                returns_dict[asset_id] = returns

        if not returns_dict:
            return self._empty_result(confidence_level, holding_period, "parametric")

        # Build returns matrix
        min_len = min(len(r) for r in returns_dict.values())
        aligned_ids = [aid for aid in asset_ids if aid in returns_dict]
        returns_matrix = np.array([
            returns_dict[aid][-min_len:] for aid in aligned_ids
        ]).T

        # Calculate mean and covariance
        mean_returns = np.mean(returns_matrix, axis=0)
        cov_matrix = np.cov(returns_matrix.T)

        weight_array = np.array([weights[aid] for aid in aligned_ids])

        # Portfolio mean and variance
        portfolio_mean = np.dot(weight_array, mean_returns)
        portfolio_var = np.dot(weight_array.T, np.dot(cov_matrix, weight_array))
        portfolio_std = np.sqrt(portfolio_var)

        # Scale for holding period
        scaled_std = portfolio_std * np.sqrt(holding_period)

        # Calculate VaR using normal distribution
        z_score = stats.norm.ppf(1 - confidence_level)
        var_percent = abs(z_score * scaled_std - portfolio_mean * holding_period)

        # CVaR for normal distribution
        pdf_value = stats.norm.pdf(z_score)
        cvar_percent = abs(scaled_std * pdf_value / (1 - confidence_level) - portfolio_mean * holding_period)

        portfolio_value = portfolio.get("total_value") or 1000000

        return VaRResult(
            var_value=portfolio_value * var_percent,
            var_percent=var_percent,
            cvar_value=portfolio_value * cvar_percent,
            cvar_percent=cvar_percent,
            confidence_level=confidence_level,
            holding_period=holding_period,
            method="parametric",
            portfolio_value=portfolio_value,
            calculation_date=date.today()
        )

    async def calculate_monte_carlo_var(
        self,
        portfolio_id: UUID,
        confidence_level: float = 0.95,
        holding_period: int = 1,
        num_simulations: int = 10000,
        lookback_days: int = 252
    ) -> VaRResult:
        """
        Calculate VaR using Monte Carlo Simulation

        Simulates many possible portfolio outcomes.

        Args:
            portfolio_id: Portfolio UUID
            confidence_level: Confidence level
            holding_period: Holding period in days
            num_simulations: Number of MC simulations
            lookback_days: Historical days for parameter estimation

        Returns:
            VaRResult
        """
        portfolio = await self.portfolio_repo.get_with_holdings(portfolio_id)
        if not portfolio or not portfolio.get("holdings"):
            return self._empty_result(confidence_level, holding_period, "monte_carlo")

        weights = {h["asset_id"]: float(h["weight"]) for h in portfolio["holdings"]}
        asset_ids = list(weights.keys())

        end_date = date.today()
        start_date = end_date - timedelta(days=lookback_days + 30)

        # Get returns
        returns_dict = {}
        for asset_id in asset_ids:
            returns = await self.price_repo.get_returns(asset_id, start_date, end_date)
            if len(returns) > 0:
                returns_dict[asset_id] = returns

        if not returns_dict:
            return self._empty_result(confidence_level, holding_period, "monte_carlo")

        # Build returns matrix
        min_len = min(len(r) for r in returns_dict.values())
        aligned_ids = [aid for aid in asset_ids if aid in returns_dict]
        returns_matrix = np.array([
            returns_dict[aid][-min_len:] for aid in aligned_ids
        ]).T

        # Estimate parameters
        mean_returns = np.mean(returns_matrix, axis=0)
        cov_matrix = np.cov(returns_matrix.T)
        weight_array = np.array([weights[aid] for aid in aligned_ids])

        # Monte Carlo simulation
        np.random.seed(42)  # For reproducibility
        simulated_returns = np.random.multivariate_normal(
            mean_returns * holding_period,
            cov_matrix * holding_period,
            num_simulations
        )

        portfolio_returns = np.dot(simulated_returns, weight_array)

        # Calculate VaR and CVaR
        var_percentile = np.percentile(portfolio_returns, (1 - confidence_level) * 100)
        var_percent = abs(var_percentile)

        cvar_returns = portfolio_returns[portfolio_returns <= var_percentile]
        cvar_percent = abs(np.mean(cvar_returns)) if len(cvar_returns) > 0 else var_percent

        portfolio_value = portfolio.get("total_value") or 1000000

        return VaRResult(
            var_value=portfolio_value * var_percent,
            var_percent=var_percent,
            cvar_value=portfolio_value * cvar_percent,
            cvar_percent=cvar_percent,
            confidence_level=confidence_level,
            holding_period=holding_period,
            method="monte_carlo",
            portfolio_value=portfolio_value,
            calculation_date=date.today()
        )

    async def calculate_component_var(
        self,
        portfolio_id: UUID,
        confidence_level: float = 0.95,
        lookback_days: int = 252
    ) -> List[ComponentVaR]:
        """
        Calculate Component VaR for each asset

        Shows how each asset contributes to total portfolio VaR.

        Returns:
            List of ComponentVaR for each asset
        """
        portfolio = await self.portfolio_repo.get_with_holdings(portfolio_id)
        if not portfolio or not portfolio.get("holdings"):
            return []

        holdings = portfolio["holdings"]
        weights = {h["asset_id"]: float(h["weight"]) for h in holdings}
        symbols = {h["asset_id"]: h.get("symbol", "N/A") for h in holdings}
        asset_ids = list(weights.keys())

        end_date = date.today()
        start_date = end_date - timedelta(days=lookback_days + 30)

        # Get returns
        returns_dict = {}
        for asset_id in asset_ids:
            returns = await self.price_repo.get_returns(asset_id, start_date, end_date)
            if len(returns) > 0:
                returns_dict[asset_id] = returns

        if not returns_dict:
            return []

        # Build returns matrix
        min_len = min(len(r) for r in returns_dict.values())
        aligned_ids = [aid for aid in asset_ids if aid in returns_dict]
        returns_matrix = np.array([
            returns_dict[aid][-min_len:] for aid in aligned_ids
        ]).T

        cov_matrix = np.cov(returns_matrix.T)
        weight_array = np.array([weights[aid] for aid in aligned_ids])

        # Portfolio variance
        portfolio_var = np.dot(weight_array.T, np.dot(cov_matrix, weight_array))
        portfolio_std = np.sqrt(portfolio_var)

        # Z-score for confidence level
        z_score = abs(stats.norm.ppf(1 - confidence_level))
        portfolio_var_value = z_score * portfolio_std

        # Calculate component VaR
        results = []
        for i, asset_id in enumerate(aligned_ids):
            # Marginal VaR: partial derivative of portfolio VaR w.r.t. weight
            marginal_var = z_score * np.dot(cov_matrix[i], weight_array) / portfolio_std

            # Component VaR: weight * marginal VaR
            component_var = weights[asset_id] * marginal_var

            # Contribution percentage
            contribution = component_var / portfolio_var_value if portfolio_var_value > 0 else 0

            results.append(ComponentVaR(
                asset_id=asset_id,
                symbol=symbols.get(asset_id, "N/A"),
                weight=weights[asset_id],
                marginal_var=marginal_var,
                component_var=component_var,
                contribution_percent=contribution * 100
            ))

        return results

    def _empty_result(
        self,
        confidence_level: float,
        holding_period: int,
        method: str
    ) -> VaRResult:
        """Return empty result when calculation fails"""
        return VaRResult(
            var_value=0,
            var_percent=0,
            cvar_value=0,
            cvar_percent=0,
            confidence_level=confidence_level,
            holding_period=holding_period,
            method=method,
            portfolio_value=0,
            calculation_date=date.today()
        )
