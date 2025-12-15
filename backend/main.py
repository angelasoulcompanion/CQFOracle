"""
CqfOracle - Quantitative Finance Platform
FastAPI Application Entry Point
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import config
from database import startup, shutdown, db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    # Startup
    logger.info(f"Starting {config.APP_NAME} v{config.APP_VERSION}")
    await startup()
    yield
    # Shutdown
    await shutdown()
    logger.info(f"{config.APP_NAME} shutdown complete")


# Create FastAPI application
app = FastAPI(
    title=config.APP_NAME,
    description=config.APP_DESCRIPTION,
    version=config.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========================================
# Health Check
# ========================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_health = await db.health_check()
    return {
        "status": "healthy" if db_health["status"] == "healthy" else "degraded",
        "app": config.APP_NAME,
        "version": config.APP_VERSION,
        "database": db_health
    }


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "app": config.APP_NAME,
        "version": config.APP_VERSION,
        "description": config.APP_DESCRIPTION,
        "docs": "/docs"
    }


# ========================================
# Import and Include Routers
# ========================================

from api.routes import assets, portfolios, mpt, metrics, risk, market, watchlist, rates

app.include_router(assets.router, prefix=f"{config.API_PREFIX}/assets", tags=["Assets"])
app.include_router(portfolios.router, prefix=f"{config.API_PREFIX}/portfolios", tags=["Portfolios"])
app.include_router(mpt.router, prefix=f"{config.API_PREFIX}/mpt", tags=["Modern Portfolio Theory"])
app.include_router(metrics.router, prefix=f"{config.API_PREFIX}/metrics", tags=["Performance Metrics"])
app.include_router(risk.router, prefix=f"{config.API_PREFIX}/risk", tags=["Risk Management"])
app.include_router(market.router, prefix=f"{config.API_PREFIX}/market", tags=["Market Data"])
app.include_router(watchlist.router, prefix=f"{config.API_PREFIX}/watchlists", tags=["Watchlists"])
app.include_router(rates.router, prefix=f"{config.API_PREFIX}/rates", tags=["Interest Rates"])


# ========================================
# Run with: cd backend && uvicorn main:app --reload
# ========================================
