"""
Main FastAPI application.
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.exceptions import (
    CustomException,
    custom_exception_handler,
    validation_exception_handler,
    http_exception_handler
)
from app.core.middleware import (
    RateLimitMiddleware,
    LoggingMiddleware,
    SecurityHeadersMiddleware
)
from app.core.database import create_tables
from app.websocket.server import router as websocket_router
from app.websocket.delta_ws_client import delta_ws_client
from app.services.realtime_service import realtime_service

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    logger.info("Starting up Trading Platform API...")

    # Create database tables
    try:
        create_tables()
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to create database tables: {e}")
        raise

    # Start real-time service
    try:
        await realtime_service.start()
        logger.info("Real-time service started")
    except Exception as e:
        logger.error(f"Failed to start real-time service: {e}")
        raise

    # Start Delta Exchange WebSocket client (will be managed by real-time service)
    try:
        await delta_ws_client.connect()
        logger.info("Delta Exchange WebSocket client connected")
    except Exception as e:
        logger.warning(f"Failed to connect to Delta Exchange WebSocket: {e}")

    # Initialize HFT engines
    try:
        from app.hft.market_data import hft_market_data_engine
        from app.hft.execution import hft_execution_engine
        from app.hft.strategies import hft_strategy_engine
        from app.hft.latency import latency_optimizer

        hft_market_data_engine.start()
        hft_execution_engine.start()
        hft_strategy_engine.start()

        # Apply standard latency optimizations
        latency_optimizer.apply_optimizations("standard")

        logger.info("HFT engines initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize HFT engines: {e}")

    # Initialize DeFi engines
    try:
        from app.defi.protocols import defi_protocol_manager
        from app.defi.amm import amm_engine
        from app.defi.liquidity import liquidity_analyzer
        from app.defi.yield_farming import yield_farming_optimizer
        from app.defi.arbitrage import cross_chain_arbitrage
        from app.defi.risk_assessment import defi_risk_assessment

        # Update protocol data on startup
        await defi_protocol_manager.update_protocol_data()

        logger.info("DeFi engines initialized successfully")

        # Initialize OMS engines
        from app.oms.order_router import smart_order_router
        from app.oms.execution_algorithms import execution_algorithm_engine
        from app.oms.market_impact import market_impact_model
        logger.info("OMS engines initialized successfully")

    except Exception as e:
        logger.error(f"Failed to initialize DeFi engines: {e}")

    yield

    # Shutdown
    logger.info("Shutting down Trading Platform API...")

    # Stop real-time service
    try:
        await realtime_service.stop()
        logger.info("Real-time service stopped")
    except Exception as e:
        logger.error(f"Error stopping real-time service: {e}")

    # Disconnect Delta Exchange WebSocket client
    try:
        await delta_ws_client.disconnect()
        logger.info("Delta Exchange WebSocket client disconnected")
    except Exception as e:
        logger.error(f"Error disconnecting Delta Exchange WebSocket: {e}")

    # Shutdown HFT engines
    try:
        from app.hft.market_data import hft_market_data_engine
        from app.hft.execution import hft_execution_engine
        from app.hft.strategies import hft_strategy_engine
        from app.hft.latency import latency_optimizer

        hft_strategy_engine.stop()
        hft_execution_engine.stop()
        hft_market_data_engine.stop()
        latency_optimizer.cleanup()

        logger.info("HFT engines shutdown successfully")
    except Exception as e:
        logger.error(f"Error shutting down HFT engines: {e}")


# Create FastAPI application
app = FastAPI(
    title="Trading Platform API",
    description="A comprehensive trading platform with Delta Exchange integration",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add custom middleware
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(LoggingMiddleware)
app.add_middleware(RateLimitMiddleware)

# Add exception handlers
app.add_exception_handler(CustomException, custom_exception_handler)
app.add_exception_handler(422, validation_exception_handler)
app.add_exception_handler(Exception, http_exception_handler)

# Include WebSocket routes
app.include_router(websocket_router, tags=["websocket"])

# Include API routes
from app.api.v1.trading_simple import router as trading_router
from app.api.v1.risk_management import router as risk_router
from app.api.v1.trading_strategies import router as strategies_router
from app.api.v1.quantitative import router as quant_router
from app.api.v1.hft import router as hft_router
from app.api.v1.defi import router as defi_router
from app.api.v1.oms import router as oms_router
from app.api.v1.realtime import router as realtime_router
from app.api.v1.user import router as user_router

app.include_router(trading_router, prefix="/api/v1/trading", tags=["trading"])
app.include_router(risk_router, prefix="/api/v1/risk", tags=["risk-management"])
app.include_router(strategies_router, prefix="/api/v1/strategies", tags=["trading-strategies"])
app.include_router(quant_router, prefix="/api/v1/quant", tags=["quantitative-analysis"])
app.include_router(hft_router, prefix="/api/v1/hft", tags=["high-frequency-trading"])
app.include_router(defi_router, prefix="/api/v1", tags=["defi-optimization"])
app.include_router(oms_router, prefix="/api/v1", tags=["order-management-system"])
app.include_router(realtime_router, prefix="/api/v1/realtime", tags=["real-time-data"])
app.include_router(user_router, prefix="/api/v1/user", tags=["user-management"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Trading Platform API",
        "version": "1.0.0",
        "status": "running",
        "environment": settings.ENVIRONMENT
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": "2024-01-01T00:00:00Z",
        "version": "1.0.0"
    }


@app.get("/metrics")
async def metrics():
    """Metrics endpoint for monitoring."""
    if not settings.METRICS_ENABLED:
        return JSONResponse(
            status_code=404,
            content={"detail": "Metrics not enabled"}
        )

    # TODO: Implement actual metrics collection
    return {
        "active_connections": 0,
        "total_requests": 0,
        "error_rate": 0.0,
        "response_time_avg": 0.0
    }


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )