"""
Stress Test Service
Scenario analysis and stress testing for portfolios
"""

from dataclasses import dataclass, field
from datetime import date
from typing import List, Dict, Optional
from uuid import UUID

import numpy as np


@dataclass
class StressScenario:
    """Definition of a stress scenario"""
    name: str
    description: str
    asset_shocks: Dict[str, float]  # symbol -> shock percentage
    market_shock: float = 0.0       # General market shock
    correlation_multiplier: float = 1.0  # Correlation stress


@dataclass
class StressTestResult:
    """Result of stress test"""
    scenario_name: str
    description: str
    portfolio_value_before: float
    portfolio_value_after: float
    pnl_change: float
    pnl_change_percent: float
    worst_assets: List[Dict]
    best_assets: List[Dict]
    test_date: date


# Pre-defined stress scenarios
PREDEFINED_SCENARIOS = {
    "market_crash": StressScenario(
        name="Market Crash",
        description="Severe market downturn similar to 2008 crisis",
        asset_shocks={},
        market_shock=-0.30,  # -30% market drop
        correlation_multiplier=1.5
    ),
    "tech_selloff": StressScenario(
        name="Tech Selloff",
        description="Technology sector specific decline",
        asset_shocks={
            "AAPL": -0.25, "MSFT": -0.25, "GOOGL": -0.28,
            "META": -0.30, "NVDA": -0.35, "AMD": -0.35
        },
        market_shock=-0.10
    ),
    "interest_rate_shock": StressScenario(
        name="Interest Rate Shock",
        description="Sharp increase in interest rates",
        asset_shocks={},
        market_shock=-0.15,
        correlation_multiplier=1.2
    ),
    "currency_crisis": StressScenario(
        name="Currency Crisis",
        description="Thai Baht depreciation scenario",
        asset_shocks={},
        market_shock=-0.20
    ),
    "pandemic": StressScenario(
        name="Pandemic Shock",
        description="Similar to COVID-19 March 2020",
        asset_shocks={},
        market_shock=-0.35,
        correlation_multiplier=2.0
    ),
    "mild_correction": StressScenario(
        name="Mild Correction",
        description="Normal market correction",
        asset_shocks={},
        market_shock=-0.10
    )
}


class StressTestService:
    """
    Stress Testing Service

    Provides scenario analysis for portfolios including:
    - Predefined historical scenarios
    - Custom stress scenarios
    - Multi-factor stress tests
    """

    def __init__(self, portfolio_repository, price_repository):
        """
        Initialize with repositories

        Args:
            portfolio_repository: PortfolioRepository instance
            price_repository: PriceRepository instance
        """
        self.portfolio_repo = portfolio_repository
        self.price_repo = price_repository

    async def run_stress_test(
        self,
        portfolio_id: UUID,
        scenario: StressScenario,
        portfolio_value: float = None
    ) -> StressTestResult:
        """
        Run a stress test on a portfolio

        Args:
            portfolio_id: Portfolio UUID
            scenario: StressScenario to apply
            portfolio_value: Current portfolio value (optional)

        Returns:
            StressTestResult
        """
        portfolio = await self.portfolio_repo.get_with_holdings(portfolio_id)
        if not portfolio or not portfolio.get("holdings"):
            return self._empty_result(scenario)

        holdings = portfolio["holdings"]

        # Get portfolio value
        if portfolio_value is None:
            portfolio_value = portfolio.get("total_value") or 1000000

        # Calculate stressed values for each holding
        asset_results = []
        total_loss = 0.0

        for holding in holdings:
            symbol = holding.get("symbol", "")
            weight = float(holding.get("weight", 0))
            current_value = portfolio_value * weight

            # Apply shock
            shock = scenario.asset_shocks.get(symbol, scenario.market_shock)

            # Adjust for correlation stress
            if scenario.correlation_multiplier != 1.0:
                # Higher correlation = more uniform losses
                shock = shock * scenario.correlation_multiplier

            stressed_value = current_value * (1 + shock)
            pnl = stressed_value - current_value

            asset_results.append({
                "symbol": symbol,
                "asset_id": str(holding["asset_id"]),
                "weight": weight,
                "current_value": current_value,
                "stressed_value": stressed_value,
                "pnl": pnl,
                "pnl_percent": shock * 100,
                "shock_applied": shock
            })

            total_loss += pnl

        # Sort by PnL
        sorted_results = sorted(asset_results, key=lambda x: x["pnl"])
        worst_assets = sorted_results[:5]
        best_assets = sorted_results[-5:][::-1]

        stressed_portfolio_value = portfolio_value + total_loss

        return StressTestResult(
            scenario_name=scenario.name,
            description=scenario.description,
            portfolio_value_before=portfolio_value,
            portfolio_value_after=stressed_portfolio_value,
            pnl_change=total_loss,
            pnl_change_percent=(total_loss / portfolio_value) * 100,
            worst_assets=worst_assets,
            best_assets=best_assets,
            test_date=date.today()
        )

    async def run_predefined_scenario(
        self,
        portfolio_id: UUID,
        scenario_name: str,
        portfolio_value: float = None
    ) -> StressTestResult:
        """
        Run a predefined stress scenario

        Args:
            portfolio_id: Portfolio UUID
            scenario_name: Name of predefined scenario
            portfolio_value: Current portfolio value

        Returns:
            StressTestResult
        """
        scenario = PREDEFINED_SCENARIOS.get(scenario_name)
        if not scenario:
            raise ValueError(f"Unknown scenario: {scenario_name}")

        return await self.run_stress_test(portfolio_id, scenario, portfolio_value)

    async def run_all_scenarios(
        self,
        portfolio_id: UUID,
        portfolio_value: float = None
    ) -> List[StressTestResult]:
        """
        Run all predefined scenarios

        Args:
            portfolio_id: Portfolio UUID
            portfolio_value: Current portfolio value

        Returns:
            List of StressTestResult for each scenario
        """
        results = []
        for scenario in PREDEFINED_SCENARIOS.values():
            result = await self.run_stress_test(portfolio_id, scenario, portfolio_value)
            results.append(result)
        return results

    async def run_custom_scenario(
        self,
        portfolio_id: UUID,
        name: str,
        description: str,
        asset_shocks: Dict[str, float],
        market_shock: float = 0.0,
        portfolio_value: float = None
    ) -> StressTestResult:
        """
        Run a custom stress scenario

        Args:
            portfolio_id: Portfolio UUID
            name: Scenario name
            description: Scenario description
            asset_shocks: Dict of symbol -> shock percent
            market_shock: Default shock for unlisted assets
            portfolio_value: Current portfolio value

        Returns:
            StressTestResult
        """
        scenario = StressScenario(
            name=name,
            description=description,
            asset_shocks=asset_shocks,
            market_shock=market_shock
        )
        return await self.run_stress_test(portfolio_id, scenario, portfolio_value)

    async def sensitivity_analysis(
        self,
        portfolio_id: UUID,
        shock_range: List[float] = None,
        portfolio_value: float = None
    ) -> List[Dict]:
        """
        Perform sensitivity analysis across range of shocks

        Args:
            portfolio_id: Portfolio UUID
            shock_range: List of shock percentages to test
            portfolio_value: Current portfolio value

        Returns:
            List of results for each shock level
        """
        if shock_range is None:
            shock_range = [-0.30, -0.25, -0.20, -0.15, -0.10, -0.05, 0, 0.05, 0.10, 0.15]

        portfolio = await self.portfolio_repo.get_with_holdings(portfolio_id)
        if not portfolio or not portfolio.get("holdings"):
            return []

        if portfolio_value is None:
            portfolio_value = portfolio.get("total_value") or 1000000

        results = []
        for shock in shock_range:
            scenario = StressScenario(
                name=f"Shock {shock*100:.0f}%",
                description=f"Uniform {shock*100:.0f}% market shock",
                asset_shocks={},
                market_shock=shock
            )

            result = await self.run_stress_test(portfolio_id, scenario, portfolio_value)
            results.append({
                "shock_percent": shock * 100,
                "portfolio_value_after": result.portfolio_value_after,
                "pnl": result.pnl_change,
                "pnl_percent": result.pnl_change_percent
            })

        return results

    def get_available_scenarios(self) -> List[Dict]:
        """Get list of available predefined scenarios"""
        return [
            {
                "name": s.name,
                "key": key,
                "description": s.description,
                "market_shock": s.market_shock * 100
            }
            for key, s in PREDEFINED_SCENARIOS.items()
        ]

    def _empty_result(self, scenario: StressScenario) -> StressTestResult:
        """Return empty result when calculation fails"""
        return StressTestResult(
            scenario_name=scenario.name,
            description=scenario.description,
            portfolio_value_before=0,
            portfolio_value_after=0,
            pnl_change=0,
            pnl_change_percent=0,
            worst_assets=[],
            best_assets=[],
            test_date=date.today()
        )
