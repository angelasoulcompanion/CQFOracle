"""
CqfOracle Configuration
Centralized configuration for Quantitative Finance Platform

Standard: DATABASE_ACCESS_STANDARD.md
"""

import os
from typing import Optional


class CqfOracleConfig:
    """Configuration for CqfOracle - Quantitative Finance Platform"""

    # ========================================
    # Database Configuration
    # ========================================
    DATABASE_URL: str = os.getenv(
        "CQFORACLE_DATABASE_URL",
        "postgresql://davidsamanyaporn@localhost:5432/CqfOracle"
    )

    # Individual connection parameters (for compatibility)
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "CqfOracle"
    DATABASE_USER: str = "davidsamanyaporn"

    # ========================================
    # Application Settings
    # ========================================
    APP_NAME: str = "CqfOracle"
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = "Quantitative Finance Platform"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    # ========================================
    # API Settings
    # ========================================
    API_PREFIX: str = "/api"
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:5173"]

    # ========================================
    # MPT Default Settings
    # ========================================
    # Risk-Free Rate Options
    RISK_FREE_RATES: dict = {
        "thai": {
            "rate": 0.0225,  # 2.25% - Thai Government Bond 1Y
            "name": "Thai Government Bond 1Y",
            "symbol": "TH1Y"
        },
        "us": {
            "rate": 0.0435,  # 4.35% - 3-Month US Treasury Bill
            "name": "3-Month US Treasury Bill",
            "symbol": "^IRX"
        }
    }
    DEFAULT_RISK_FREE_RATE_KEY: str = "thai"  # Default to Thai
    DEFAULT_RISK_FREE_RATE: float = 0.0225  # Thai Gov Bond 1Y (backward compatibility)
    DEFAULT_BENCHMARK: str = "^SET"  # SET Index
    TRADING_DAYS_PER_YEAR: int = 252

    # ========================================
    # Data Source Settings
    # ========================================
    YAHOO_FINANCE_ENABLED: bool = True
    PRICE_HISTORY_DAYS: int = 365  # Default days of price history to fetch

    # ========================================
    # Risk Management Settings
    # ========================================
    VAR_CONFIDENCE_LEVEL: float = 0.95
    VAR_HOLDING_PERIOD: int = 1  # days

    # ========================================
    # Monte Carlo Settings
    # ========================================
    MC_DEFAULT_SIMULATIONS: int = 10000
    MC_DEFAULT_TIME_STEPS: int = 252

    # ========================================
    # Optimization Settings
    # ========================================
    OPTIMIZATION_MAX_ITERATIONS: int = 1000
    OPTIMIZATION_TOLERANCE: float = 1e-8

    @classmethod
    def validate(cls) -> bool:
        """Validate configuration"""
        if not cls.DATABASE_URL:
            raise ValueError("DATABASE_URL is required")
        return True

    @classmethod
    def get_database_url(cls) -> str:
        """Get database URL"""
        return cls.DATABASE_URL

    @classmethod
    def get_settings_dict(cls) -> dict:
        """Get all settings as dictionary (for logging/debugging)"""
        return {
            "app_name": cls.APP_NAME,
            "app_version": cls.APP_VERSION,
            "database_name": cls.DATABASE_NAME,
            "debug": cls.DEBUG,
            "default_risk_free_rate": cls.DEFAULT_RISK_FREE_RATE,
            "default_benchmark": cls.DEFAULT_BENCHMARK,
        }


# Global config instance
config = CqfOracleConfig()
