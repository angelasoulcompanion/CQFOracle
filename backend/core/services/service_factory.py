"""
Service Factory
Dependency injection and service instantiation
"""

from typing import Optional

from database import db, CqfOracleDatabase
from core.repositories import (
    AssetRepository,
    PortfolioRepository,
    PriceRepository,
    TransactionRepository
)
from core.services.mpt import OptimizationService, EfficientFrontierService
from core.services.risk import VaRService, StressTestService
from core.services.metrics import ReturnsService, RiskMetricsService
from core.services.data import PriceFetcherService


class ServiceFactory:
    """
    Factory for creating services with proper dependency injection

    Usage:
        factory = ServiceFactory(db)
        optimization_service = factory.get_optimization_service()
        var_service = factory.get_var_service()
    """

    def __init__(self, database: CqfOracleDatabase = None):
        """
        Initialize factory with database connection

        Args:
            database: CqfOracleDatabase instance (defaults to global db)
        """
        self._db = database or db

        # Initialize repositories
        self._asset_repo: Optional[AssetRepository] = None
        self._portfolio_repo: Optional[PortfolioRepository] = None
        self._price_repo: Optional[PriceRepository] = None
        self._transaction_repo: Optional[TransactionRepository] = None

        # Initialize services
        self._optimization_service: Optional[OptimizationService] = None
        self._frontier_service: Optional[EfficientFrontierService] = None
        self._var_service: Optional[VaRService] = None
        self._stress_test_service: Optional[StressTestService] = None
        self._returns_service: Optional[ReturnsService] = None
        self._risk_metrics_service: Optional[RiskMetricsService] = None
        self._price_fetcher_service: Optional[PriceFetcherService] = None

    # ========================================
    # Repositories (lazy instantiation)
    # ========================================

    @property
    def asset_repo(self) -> AssetRepository:
        if self._asset_repo is None:
            self._asset_repo = AssetRepository(self._db)
        return self._asset_repo

    @property
    def portfolio_repo(self) -> PortfolioRepository:
        if self._portfolio_repo is None:
            self._portfolio_repo = PortfolioRepository(self._db)
        return self._portfolio_repo

    @property
    def price_repo(self) -> PriceRepository:
        if self._price_repo is None:
            self._price_repo = PriceRepository(self._db)
        return self._price_repo

    @property
    def transaction_repo(self) -> TransactionRepository:
        if self._transaction_repo is None:
            self._transaction_repo = TransactionRepository(self._db)
        return self._transaction_repo

    # ========================================
    # Services (lazy instantiation)
    # ========================================

    def get_optimization_service(self) -> OptimizationService:
        """Get portfolio optimization service"""
        if self._optimization_service is None:
            self._optimization_service = OptimizationService(self.price_repo)
        return self._optimization_service

    def get_frontier_service(self) -> EfficientFrontierService:
        """Get efficient frontier service"""
        if self._frontier_service is None:
            self._frontier_service = EfficientFrontierService(self.price_repo)
        return self._frontier_service

    def get_var_service(self) -> VaRService:
        """Get Value at Risk service"""
        if self._var_service is None:
            self._var_service = VaRService(self.price_repo, self.portfolio_repo)
        return self._var_service

    def get_stress_test_service(self) -> StressTestService:
        """Get stress testing service"""
        if self._stress_test_service is None:
            self._stress_test_service = StressTestService(
                self.portfolio_repo, self.price_repo
            )
        return self._stress_test_service

    def get_returns_service(self) -> ReturnsService:
        """Get returns calculation service"""
        if self._returns_service is None:
            self._returns_service = ReturnsService(
                self.price_repo, self.portfolio_repo
            )
        return self._returns_service

    def get_risk_metrics_service(self) -> RiskMetricsService:
        """Get risk metrics service"""
        if self._risk_metrics_service is None:
            self._risk_metrics_service = RiskMetricsService(
                self.price_repo, self.portfolio_repo
            )
        return self._risk_metrics_service

    def get_price_fetcher_service(self) -> PriceFetcherService:
        """Get price fetcher service"""
        if self._price_fetcher_service is None:
            self._price_fetcher_service = PriceFetcherService(
                self.asset_repo, self.price_repo
            )
        return self._price_fetcher_service


# Global factory instance
_factory: Optional[ServiceFactory] = None


def get_service_factory() -> ServiceFactory:
    """
    Get global service factory instance

    Usage:
        factory = get_service_factory()
        service = factory.get_optimization_service()
    """
    global _factory
    if _factory is None:
        _factory = ServiceFactory()
    return _factory


# Convenience functions for FastAPI dependencies
def get_asset_repository() -> AssetRepository:
    """FastAPI dependency for asset repository"""
    return get_service_factory().asset_repo


def get_portfolio_repository() -> PortfolioRepository:
    """FastAPI dependency for portfolio repository"""
    return get_service_factory().portfolio_repo


def get_price_repository() -> PriceRepository:
    """FastAPI dependency for price repository"""
    return get_service_factory().price_repo


def get_transaction_repository() -> TransactionRepository:
    """FastAPI dependency for transaction repository"""
    return get_service_factory().transaction_repo


def get_optimization_service() -> OptimizationService:
    """FastAPI dependency for optimization service"""
    return get_service_factory().get_optimization_service()


def get_var_service() -> VaRService:
    """FastAPI dependency for VaR service"""
    return get_service_factory().get_var_service()


def get_stress_test_service() -> StressTestService:
    """FastAPI dependency for stress test service"""
    return get_service_factory().get_stress_test_service()


def get_returns_service() -> ReturnsService:
    """FastAPI dependency for returns service"""
    return get_service_factory().get_returns_service()


def get_risk_metrics_service() -> RiskMetricsService:
    """FastAPI dependency for risk metrics service"""
    return get_service_factory().get_risk_metrics_service()


def get_price_fetcher_service() -> PriceFetcherService:
    """FastAPI dependency for price fetcher service"""
    return get_service_factory().get_price_fetcher_service()
