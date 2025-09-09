"""
High-Frequency Trading API Endpoints.
Ultra-low latency trading operations and monitoring.
"""
import asyncio
import time
import uuid
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, HTTPException, Depends, Query, status
from pydantic import BaseModel, Field
import numpy as np
import pandas as pd

from app.core.auth import get_current_user
from app.hft.market_data import hft_market_data_engine, TickData, Level2Data
from app.hft.order_book import order_book_engine, Order, OrderSide, OrderType
from app.hft.execution import hft_execution_engine, ExecutionOrder, ExecutionAlgorithm
from app.hft.strategies import (
    hft_strategy_engine, MarketMakingStrategy, MomentumStrategy,
    MeanReversionStrategy, StatisticalArbitrageStrategy
)
from app.hft.backtesting import (
    hft_backtest_engine, HFTBacktestConfig, HFTTickData,
    market_making_strategy, momentum_strategy, mean_reversion_strategy
)
from app.hft.optimization import (
    genetic_optimizer, walk_forward_optimizer, ParameterRange, OptimizationConfig
)
from app.hft.exchange_connector import (
    exchange_manager, BinanceConnector, CoinbaseProConnector, ExchangeCredentials, ExchangeType
)
from app.hft.risk_management import (
    risk_monitor, paper_trading, RiskLimits, RiskLevel
)
from app.hft.latency import latency_optimizer

import structlog
logger = structlog.get_logger(__name__)

router = APIRouter()


# Request Models
class TickDataRequest(BaseModel):
    symbol: str = Field(..., description="Trading symbol")
    price: float = Field(..., gt=0, description="Tick price")
    size: float = Field(..., gt=0, description="Tick size")
    side: str = Field(..., pattern="^(buy|sell)$", description="Trade side")
    trade_id: Optional[str] = Field(None, description="Trade ID")


class Level2DataRequest(BaseModel):
    symbol: str = Field(..., description="Trading symbol")
    bids: List[List[float]] = Field(..., description="Bid levels [[price, size], ...]")
    asks: List[List[float]] = Field(..., description="Ask levels [[price, size], ...]")


class ExecutionOrderRequest(BaseModel):
    symbol: str = Field(..., description="Trading symbol")
    side: str = Field(..., pattern="^(buy|sell)$", description="Order side")
    total_size: float = Field(..., gt=0, description="Total order size")
    algorithm: str = Field(..., description="Execution algorithm")
    time_horizon: Optional[int] = Field(None, ge=1, le=3600, description="Time horizon in seconds")
    participation_rate: Optional[float] = Field(None, ge=0.01, le=1.0, description="Participation rate for POV")
    slice_size: Optional[float] = Field(None, gt=0, description="Slice size for Iceberg")
    price_limit: Optional[float] = Field(None, gt=0, description="Price limit")


class StrategyRequest(BaseModel):
    strategy_type: str = Field(..., description="Strategy type")
    symbols: List[str] = Field(..., description="List of symbols")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Strategy parameters")


class LatencyOptimizationRequest(BaseModel):
    level: str = Field(default="standard", pattern="^(standard|aggressive|extreme)$", description="Optimization level")
    exchange_endpoints: List[str] = Field(default_factory=list, description="Exchange endpoints to monitor")


# HFT Market Data Endpoints
@router.post("/market-data/tick")
async def submit_tick_data(
    request: TickDataRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit tick data for processing."""
    try:
        with latency_optimizer.measure_operation("api", "tick_submission"):
            tick = TickData(
                symbol=request.symbol,
                timestamp=time.time(),
                price=request.price,
                size=request.size,
                side=request.side,
                trade_id=request.trade_id
            )
            
            # Process tick
            result = await hft_market_data_engine.process_tick_async(tick)
            
            return {
                "tick_processed": True,
                "symbol": request.symbol,
                "processing_time_ms": result.get('processing_time', 0) if result else 0,
                "metrics": result.get('metrics', {}) if result else {}
            }
            
    except Exception as e:
        logger.error(f"Error processing tick data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tick processing failed: {str(e)}"
        )


@router.post("/market-data/level2")
async def submit_level2_data(
    request: Level2DataRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit Level 2 order book data."""
    try:
        with latency_optimizer.measure_operation("api", "level2_submission"):
            level2 = Level2Data(
                symbol=request.symbol,
                timestamp=time.time(),
                bids=[(price, size) for price, size in request.bids],
                asks=[(price, size) for price, size in request.asks]
            )
            
            # Process Level 2 data
            result = await hft_market_data_engine.process_level2_async(level2)
            
            return {
                "level2_processed": True,
                "symbol": request.symbol,
                "best_bid": level2.best_bid,
                "best_ask": level2.best_ask,
                "spread": level2.spread,
                "mid_price": level2.mid_price,
                "microstructure": result.get('microstructure', {}) if result else {}
            }
            
    except Exception as e:
        logger.error(f"Error processing Level 2 data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Level 2 processing failed: {str(e)}"
        )


@router.get("/market-data/snapshot/{symbol}")
async def get_market_snapshot(
    symbol: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get real-time market snapshot for symbol."""
    try:
        with latency_optimizer.measure_operation("api", "market_snapshot"):
            snapshot = hft_market_data_engine.get_market_snapshot(symbol)
            
            if not snapshot:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"No market data found for symbol {symbol}"
                )
            
            return {
                "snapshot": snapshot,
                "timestamp": time.time()
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting market snapshot: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Market snapshot failed: {str(e)}"
        )


@router.get("/market-data/performance")
async def get_market_data_performance(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get market data processing performance statistics."""
    try:
        stats = hft_market_data_engine.get_performance_stats()
        
        return {
            "performance_stats": stats,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error getting performance stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Performance stats failed: {str(e)}"
        )


# HFT Order Book Endpoints
@router.get("/order-book/{symbol}")
async def get_order_book(
    symbol: str,
    levels: int = Query(default=10, ge=1, le=50, description="Number of price levels"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get order book snapshot for symbol."""
    try:
        with latency_optimizer.measure_operation("api", "order_book_snapshot"):
            snapshot = order_book_engine.get_book_snapshot(symbol)
            
            if not snapshot:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"No order book found for symbol {symbol}"
                )
            
            return {
                "order_book": snapshot,
                "timestamp": time.time()
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting order book: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Order book retrieval failed: {str(e)}"
        )


@router.post("/order-book/{symbol}/market-order")
async def execute_market_order(
    symbol: str,
    side: str = Query(..., pattern="^(buy|sell)$", description="Order side"),
    size: float = Query(..., gt=0, description="Order size"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Execute market order against order book."""
    try:
        with latency_optimizer.measure_operation("api", "market_order_execution"):
            order_side = OrderSide.BUY if side == "buy" else OrderSide.SELL
            
            trades = order_book_engine.execute_market_order(symbol, order_side, size)
            
            return {
                "trades_executed": len(trades),
                "trades": trades,
                "total_filled": sum(trade['size'] for trade in trades),
                "avg_price": np.mean([trade['price'] for trade in trades]) if trades else 0,
                "timestamp": time.time()
            }
            
    except Exception as e:
        logger.error(f"Error executing market order: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Market order execution failed: {str(e)}"
        )


@router.get("/order-book/statistics")
async def get_order_book_statistics(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get cross-book statistics."""
    try:
        stats = order_book_engine.calculate_cross_book_metrics()
        all_snapshots = order_book_engine.get_all_snapshots()
        
        return {
            "cross_book_metrics": stats,
            "individual_books": all_snapshots,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error getting order book statistics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Order book statistics failed: {str(e)}"
        )


# HFT Execution Endpoints
@router.post("/execution/submit-order")
async def submit_execution_order(
    request: ExecutionOrderRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit execution order with specified algorithm."""
    try:
        with latency_optimizer.measure_operation("api", "execution_order_submission"):
            # Parse algorithm
            algorithm_map = {
                'twap': ExecutionAlgorithm.TWAP,
                'vwap': ExecutionAlgorithm.VWAP,
                'pov': ExecutionAlgorithm.POV,
                'iceberg': ExecutionAlgorithm.ICEBERG,
                'sniper': ExecutionAlgorithm.SNIPER,
                'market_making': ExecutionAlgorithm.MARKET_MAKING
            }
            
            if request.algorithm.lower() not in algorithm_map:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unknown algorithm: {request.algorithm}"
                )
            
            algorithm = algorithm_map[request.algorithm.lower()]
            side = OrderSide.BUY if request.side == "buy" else OrderSide.SELL
            
            execution_order = ExecutionOrder(
                order_id=f"exec_{uuid.uuid4().hex[:8]}",
                symbol=request.symbol,
                side=side,
                total_size=request.total_size,
                algorithm=algorithm,
                time_horizon=request.time_horizon,
                participation_rate=request.participation_rate,
                slice_size=request.slice_size,
                price_limit=request.price_limit
            )
            
            order_id = hft_execution_engine.submit_execution_order(execution_order)
            
            return {
                "order_submitted": True,
                "order_id": order_id,
                "algorithm": request.algorithm,
                "symbol": request.symbol,
                "total_size": request.total_size,
                "timestamp": time.time()
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting execution order: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Execution order submission failed: {str(e)}"
        )


@router.get("/execution/status/{order_id}")
async def get_execution_status(
    order_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get execution order status."""
    try:
        status_info = hft_execution_engine.get_execution_status(order_id)
        
        if not status_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Execution order {order_id} not found"
            )
        
        return {
            "execution_status": status_info,
            "timestamp": time.time()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting execution status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Execution status retrieval failed: {str(e)}"
        )


@router.delete("/execution/cancel/{order_id}")
async def cancel_execution_order(
    order_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Cancel execution order."""
    try:
        with latency_optimizer.measure_operation("api", "execution_order_cancellation"):
            cancelled = hft_execution_engine.cancel_execution_order(order_id)
            
            if not cancelled:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Execution order {order_id} not found"
                )
            
            return {
                "order_cancelled": True,
                "order_id": order_id,
                "timestamp": time.time()
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling execution order: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Execution order cancellation failed: {str(e)}"
        )


@router.get("/execution/performance")
async def get_execution_performance(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get execution engine performance metrics."""
    try:
        metrics = hft_execution_engine.get_performance_metrics()
        
        return {
            "execution_metrics": metrics,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error getting execution performance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Execution performance retrieval failed: {str(e)}"
        )


# HFT Strategy Endpoints
@router.post("/strategies/create")
async def create_hft_strategy(
    request: StrategyRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create and add HFT strategy."""
    try:
        strategy_type = request.strategy_type.lower()
        
        if strategy_type == "market_making":
            spread_target = request.parameters.get('spread_target', 0.001)
            strategy = MarketMakingStrategy(request.symbols, spread_target)
            
        elif strategy_type == "momentum":
            lookback_ticks = request.parameters.get('lookback_ticks', 100)
            strategy = MomentumStrategy(request.symbols, lookback_ticks)
            
        elif strategy_type == "mean_reversion":
            lookback_period = request.parameters.get('lookback_period', 200)
            strategy = MeanReversionStrategy(request.symbols, lookback_period)
            
        elif strategy_type == "statistical_arbitrage":
            symbol_pairs = request.parameters.get('symbol_pairs', [])
            if not symbol_pairs:
                # Create pairs from symbols
                symbols = request.symbols
                symbol_pairs = [(symbols[i], symbols[j]) for i in range(len(symbols)) 
                               for j in range(i+1, len(symbols))]
            strategy = StatisticalArbitrageStrategy(symbol_pairs)
            
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown strategy type: {request.strategy_type}"
            )
        
        hft_strategy_engine.add_strategy(strategy)
        
        return {
            "strategy_created": True,
            "strategy_name": strategy.name,
            "strategy_type": request.strategy_type,
            "symbols": request.symbols,
            "parameters": request.parameters,
            "timestamp": time.time()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating HFT strategy: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Strategy creation failed: {str(e)}"
        )


@router.post("/strategies/{strategy_name}/activate")
async def activate_strategy(
    strategy_name: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Activate HFT strategy."""
    try:
        hft_strategy_engine.activate_strategy(strategy_name)
        
        return {
            "strategy_activated": True,
            "strategy_name": strategy_name,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error activating strategy: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Strategy activation failed: {str(e)}"
        )


@router.post("/strategies/{strategy_name}/deactivate")
async def deactivate_strategy(
    strategy_name: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Deactivate HFT strategy."""
    try:
        hft_strategy_engine.deactivate_strategy(strategy_name)
        
        return {
            "strategy_deactivated": True,
            "strategy_name": strategy_name,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error deactivating strategy: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Strategy deactivation failed: {str(e)}"
        )


@router.get("/strategies/performance")
async def get_strategy_performance(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get performance metrics for all HFT strategies."""
    try:
        performance = hft_strategy_engine.get_strategy_performance()
        engine_stats = hft_strategy_engine.get_engine_statistics()
        
        return {
            "strategy_performance": performance,
            "engine_statistics": engine_stats,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error getting strategy performance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Strategy performance retrieval failed: {str(e)}"
        )


# Latency Optimization Endpoints
@router.post("/latency/optimize")
async def optimize_latency(
    request: LatencyOptimizationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Apply latency optimizations."""
    try:
        latency_optimizer.apply_optimizations(request.level)
        
        if request.exchange_endpoints:
            # Start network monitoring in background
            asyncio.create_task(latency_optimizer.start_monitoring(request.exchange_endpoints))
        
        return {
            "optimizations_applied": True,
            "optimization_level": request.level,
            "monitoring_endpoints": request.exchange_endpoints,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error applying latency optimizations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Latency optimization failed: {str(e)}"
        )


@router.get("/latency/report")
async def get_latency_report(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get comprehensive latency report."""
    try:
        report = latency_optimizer.get_latency_report()
        
        return {
            "latency_report": report,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error getting latency report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Latency report generation failed: {str(e)}"
        )


# HFT Backtesting Endpoints
class HFTBacktestRequest(BaseModel):
    """HFT backtest request model."""
    strategy_type: str = Field(..., description="Strategy type (market_making, momentum, mean_reversion)")
    symbols: List[str] = Field(..., description="List of symbols to trade")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Strategy parameters")
    config: Dict[str, Any] = Field(default_factory=dict, description="Backtest configuration")
    tick_data: List[Dict[str, Any]] = Field(..., description="Tick data for backtesting")


class OptimizationRequest(BaseModel):
    """Strategy optimization request model."""
    strategy_type: str = Field(..., description="Strategy type")
    symbols: List[str] = Field(..., description="List of symbols")
    parameter_ranges: Dict[str, Dict[str, Any]] = Field(..., description="Parameter ranges for optimization")
    optimization_config: Dict[str, Any] = Field(default_factory=dict, description="Optimization configuration")
    tick_data: List[Dict[str, Any]] = Field(..., description="Tick data for optimization")


@router.post("/backtesting/run")
async def run_hft_backtest(
    request: HFTBacktestRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Run HFT strategy backtest."""
    try:
        # Parse backtest configuration
        config_dict = request.config
        backtest_config = HFTBacktestConfig(
            initial_capital=config_dict.get('initial_capital', 1000000.0),
            maker_fee=config_dict.get('maker_fee', 0.5),
            taker_fee=config_dict.get('taker_fee', 2.0),
            parallel_processing=config_dict.get('parallel_processing', True),
            num_workers=config_dict.get('num_workers', 4)
        )

        # Convert tick data
        tick_data = []
        for tick_dict in request.tick_data:
            tick = HFTTickData(
                timestamp=tick_dict['timestamp'],
                symbol=tick_dict['symbol'],
                price=tick_dict['price'],
                size=tick_dict['size'],
                side=tick_dict['side'],
                bid_price=tick_dict.get('bid_price'),
                ask_price=tick_dict.get('ask_price'),
                bid_size=tick_dict.get('bid_size'),
                ask_size=tick_dict.get('ask_size')
            )
            tick_data.append(tick)

        # Select strategy function
        strategy_functions = {
            'market_making': market_making_strategy,
            'momentum': momentum_strategy,
            'mean_reversion': mean_reversion_strategy
        }

        if request.strategy_type not in strategy_functions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown strategy type: {request.strategy_type}"
            )

        strategy_func = strategy_functions[request.strategy_type]

        # Run backtest
        engine = hft_backtest_engine
        engine.config = backtest_config

        performance = await engine.run_backtest_async(tick_data, strategy_func)

        return {
            "backtest_completed": True,
            "strategy_type": request.strategy_type,
            "symbols": request.symbols,
            "performance": performance,
            "config": config_dict,
            "timestamp": time.time()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error running HFT backtest: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"HFT backtest failed: {str(e)}"
        )


@router.post("/optimization/genetic")
async def run_genetic_optimization(
    request: OptimizationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Run genetic algorithm optimization for HFT strategy."""
    try:
        # Parse optimization configuration
        opt_config_dict = request.optimization_config
        opt_config = OptimizationConfig(
            population_size=opt_config_dict.get('population_size', 50),
            generations=opt_config_dict.get('generations', 100),
            mutation_rate=opt_config_dict.get('mutation_rate', 0.1),
            crossover_rate=opt_config_dict.get('crossover_rate', 0.8),
            parallel_processing=opt_config_dict.get('parallel_processing', True)
        )

        # Parse parameter ranges
        parameter_ranges = {}
        for param_name, range_dict in request.parameter_ranges.items():
            parameter_ranges[param_name] = ParameterRange(
                name=param_name,
                min_value=range_dict['min_value'],
                max_value=range_dict['max_value'],
                is_integer=range_dict.get('is_integer', False)
            )

        # Convert tick data
        tick_data = []
        for tick_dict in request.tick_data:
            tick = HFTTickData(
                timestamp=tick_dict['timestamp'],
                symbol=tick_dict['symbol'],
                price=tick_dict['price'],
                size=tick_dict['size'],
                side=tick_dict['side'],
                bid_price=tick_dict.get('bid_price'),
                ask_price=tick_dict.get('ask_price'),
                bid_size=tick_dict.get('bid_size'),
                ask_size=tick_dict.get('ask_size')
            )
            tick_data.append(tick)

        # Select strategy function
        strategy_functions = {
            'market_making': market_making_strategy,
            'momentum': momentum_strategy,
            'mean_reversion': mean_reversion_strategy
        }

        if request.strategy_type not in strategy_functions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown strategy type: {request.strategy_type}"
            )

        strategy_func = strategy_functions[request.strategy_type]

        # Run optimization
        optimizer = genetic_optimizer
        optimizer.config = opt_config

        optimization_result = await optimizer.optimize_strategy(
            tick_data, strategy_func, parameter_ranges
        )

        return {
            "optimization_completed": True,
            "strategy_type": request.strategy_type,
            "symbols": request.symbols,
            "optimization_result": optimization_result,
            "timestamp": time.time()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error running genetic optimization: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Genetic optimization failed: {str(e)}"
        )


@router.post("/optimization/walk-forward")
async def run_walk_forward_analysis(
    request: OptimizationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Run walk-forward analysis for strategy validation."""
    try:
        # Parse optimization configuration
        opt_config_dict = request.optimization_config
        opt_config = OptimizationConfig(
            walk_forward_steps=opt_config_dict.get('walk_forward_steps', 5),
            train_ratio=opt_config_dict.get('train_ratio', 0.7),
            parallel_processing=opt_config_dict.get('parallel_processing', True)
        )

        # Parse parameter ranges
        parameter_ranges = {}
        for param_name, range_dict in request.parameter_ranges.items():
            parameter_ranges[param_name] = ParameterRange(
                name=param_name,
                min_value=range_dict['min_value'],
                max_value=range_dict['max_value'],
                is_integer=range_dict.get('is_integer', False)
            )

        # Convert tick data
        tick_data = []
        for tick_dict in request.tick_data:
            tick = HFTTickData(
                timestamp=tick_dict['timestamp'],
                symbol=tick_dict['symbol'],
                price=tick_dict['price'],
                size=tick_dict['size'],
                side=tick_dict['side'],
                bid_price=tick_dict.get('bid_price'),
                ask_price=tick_dict.get('ask_price'),
                bid_size=tick_dict.get('bid_size'),
                ask_size=tick_dict.get('ask_size')
            )
            tick_data.append(tick)

        # Select strategy function
        strategy_functions = {
            'market_making': market_making_strategy,
            'momentum': momentum_strategy,
            'mean_reversion': mean_reversion_strategy
        }

        if request.strategy_type not in strategy_functions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown strategy type: {request.strategy_type}"
            )

        strategy_func = strategy_functions[request.strategy_type]

        # Run walk-forward analysis
        wf_optimizer = walk_forward_optimizer
        wf_optimizer.config = opt_config

        wf_result = await wf_optimizer.run_walk_forward_analysis(
            tick_data, strategy_func, parameter_ranges
        )

        return {
            "walk_forward_completed": True,
            "strategy_type": request.strategy_type,
            "symbols": request.symbols,
            "walk_forward_result": wf_result,
            "timestamp": time.time()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error running walk-forward analysis: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Walk-forward analysis failed: {str(e)}"
        )


# Exchange Connectivity Endpoints
class ExchangeConnectionRequest(BaseModel):
    """Exchange connection request model."""
    exchange_type: str = Field(..., description="Exchange type (binance, coinbase_pro)")
    api_key: str = Field(..., description="API key")
    api_secret: str = Field(..., description="API secret")
    passphrase: Optional[str] = Field(None, description="Passphrase (for Coinbase Pro)")
    sandbox: bool = Field(True, description="Use sandbox/testnet")


class LiveOrderRequest(BaseModel):
    """Live order request model."""
    exchange: str = Field(..., description="Exchange name")
    symbol: str = Field(..., description="Trading symbol")
    side: str = Field(..., pattern="^(buy|sell)$", description="Order side")
    quantity: float = Field(..., gt=0, description="Order quantity")
    order_type: str = Field(default="market", description="Order type")
    price: Optional[float] = Field(None, description="Order price (for limit orders)")


@router.post("/exchange/connect")
async def connect_exchange(
    request: ExchangeConnectionRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Connect to exchange for live trading."""
    try:
        # Create credentials
        credentials = ExchangeCredentials(
            api_key=request.api_key,
            api_secret=request.api_secret,
            passphrase=request.passphrase,
            sandbox=request.sandbox
        )

        # Create connector
        if request.exchange_type.lower() == 'binance':
            connector = BinanceConnector(credentials)
        elif request.exchange_type.lower() == 'coinbase_pro':
            connector = CoinbaseProConnector(credentials)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported exchange type: {request.exchange_type}"
            )

        # Connect to exchange
        await connector.connect()

        # Add to exchange manager
        exchange_name = f"{request.exchange_type}_{int(time.time())}"
        exchange_manager.add_exchange(exchange_name, connector)

        return {
            "exchange_connected": True,
            "exchange_name": exchange_name,
            "exchange_type": request.exchange_type,
            "is_authenticated": connector.is_authenticated,
            "sandbox": request.sandbox,
            "timestamp": time.time()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error connecting to exchange: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Exchange connection failed: {str(e)}"
        )


@router.post("/exchange/order")
async def place_live_order(
    request: LiveOrderRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Place live order on exchange."""
    try:
        # Get exchange connector
        connector = exchange_manager.get_connector(request.exchange)
        if not connector:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Exchange {request.exchange} not found"
            )

        # Check risk limits
        can_place, reason = risk_monitor.can_place_order(
            request.symbol, request.side, request.quantity, request.price or 0.0
        )

        if not can_place:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Order blocked by risk management: {reason}"
            )

        # Place order
        order = await connector.place_order(
            symbol=request.symbol,
            side=request.side,
            quantity=request.quantity,
            order_type=request.order_type,
            price=request.price
        )

        # Update risk monitor
        risk_monitor.update_order(order)

        return {
            "order_placed": True,
            "order": order.to_dict(),
            "exchange": request.exchange,
            "timestamp": time.time()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error placing live order: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Live order placement failed: {str(e)}"
        )


@router.delete("/exchange/order/{exchange}/{order_id}")
async def cancel_live_order(
    exchange: str,
    order_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Cancel live order on exchange."""
    try:
        # Get exchange connector
        connector = exchange_manager.get_connector(exchange)
        if not connector:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Exchange {exchange} not found"
            )

        # Cancel order
        cancelled = await connector.cancel_order(order_id)

        return {
            "order_cancelled": cancelled,
            "order_id": order_id,
            "exchange": exchange,
            "timestamp": time.time()
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling live order: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Live order cancellation failed: {str(e)}"
        )


# Risk Management Endpoints
class RiskLimitsRequest(BaseModel):
    """Risk limits configuration request."""
    max_position_size: Optional[float] = None
    max_daily_loss: Optional[float] = None
    max_drawdown: Optional[float] = None
    max_latency_ms: Optional[float] = None
    max_spread_bps: Optional[float] = None


@router.post("/risk/configure")
async def configure_risk_limits(
    request: RiskLimitsRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Configure risk management limits."""
    try:
        # Update risk limits
        if request.max_position_size is not None:
            risk_monitor.risk_limits.max_position_size = request.max_position_size
        if request.max_daily_loss is not None:
            risk_monitor.risk_limits.max_daily_loss = request.max_daily_loss
        if request.max_drawdown is not None:
            risk_monitor.risk_limits.max_drawdown = request.max_drawdown
        if request.max_latency_ms is not None:
            risk_monitor.risk_limits.max_latency_ms = request.max_latency_ms
        if request.max_spread_bps is not None:
            risk_monitor.risk_limits.max_spread_bps = request.max_spread_bps

        return {
            "risk_limits_updated": True,
            "current_limits": {
                "max_position_size": risk_monitor.risk_limits.max_position_size,
                "max_daily_loss": risk_monitor.risk_limits.max_daily_loss,
                "max_drawdown": risk_monitor.risk_limits.max_drawdown,
                "max_latency_ms": risk_monitor.risk_limits.max_latency_ms,
                "max_spread_bps": risk_monitor.risk_limits.max_spread_bps
            },
            "timestamp": time.time()
        }

    except Exception as e:
        logger.error(f"Error configuring risk limits: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Risk limits configuration failed: {str(e)}"
        )


@router.get("/risk/status")
async def get_risk_status(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get current risk management status."""
    try:
        risk_summary = risk_monitor.get_risk_summary()

        return {
            "risk_status": risk_summary,
            "monitoring_active": risk_monitor.is_monitoring,
            "timestamp": time.time()
        }

    except Exception as e:
        logger.error(f"Error getting risk status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Risk status retrieval failed: {str(e)}"
        )


@router.post("/risk/start-monitoring")
async def start_risk_monitoring(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Start risk monitoring."""
    try:
        risk_monitor.start_monitoring()

        return {
            "risk_monitoring_started": True,
            "timestamp": time.time()
        }

    except Exception as e:
        logger.error(f"Error starting risk monitoring: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Risk monitoring start failed: {str(e)}"
        )


@router.post("/risk/stop-monitoring")
async def stop_risk_monitoring(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Stop risk monitoring."""
    try:
        risk_monitor.stop_monitoring()

        return {
            "risk_monitoring_stopped": True,
            "timestamp": time.time()
        }

    except Exception as e:
        logger.error(f"Error stopping risk monitoring: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Risk monitoring stop failed: {str(e)}"
        )


# Paper Trading Endpoints
@router.post("/paper-trading/activate")
async def activate_paper_trading(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Activate paper trading mode."""
    try:
        paper_trading.activate()

        return {
            "paper_trading_activated": True,
            "initial_capital": paper_trading.initial_capital,
            "timestamp": time.time()
        }

    except Exception as e:
        logger.error(f"Error activating paper trading: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Paper trading activation failed: {str(e)}"
        )


@router.post("/paper-trading/deactivate")
async def deactivate_paper_trading(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Deactivate paper trading mode."""
    try:
        paper_trading.deactivate()

        return {
            "paper_trading_deactivated": True,
            "timestamp": time.time()
        }

    except Exception as e:
        logger.error(f"Error deactivating paper trading: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Paper trading deactivation failed: {str(e)}"
        )


@router.get("/paper-trading/performance")
async def get_paper_trading_performance(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get paper trading performance."""
    try:
        performance = paper_trading.get_paper_performance()

        return {
            "paper_performance": performance,
            "timestamp": time.time()
        }

    except Exception as e:
        logger.error(f"Error getting paper trading performance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Paper trading performance retrieval failed: {str(e)}"
        )


# System Status Endpoint
@router.get("/system/status")
async def get_hft_system_status(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get overall HFT system status."""
    try:
        with latency_optimizer.measure_operation("api", "system_status"):
            status_info = {
                "market_data_engine": {
                    "is_running": hft_market_data_engine.is_running,
                    "performance": hft_market_data_engine.get_performance_stats()
                },
                "execution_engine": {
                    "is_running": hft_execution_engine.is_running,
                    "performance": hft_execution_engine.get_performance_metrics()
                },
                "strategy_engine": {
                    "is_running": hft_strategy_engine.is_running,
                    "statistics": hft_strategy_engine.get_engine_statistics()
                },
                "latency_optimizer": {
                    "is_optimized": latency_optimizer.is_optimized,
                    "optimization_level": latency_optimizer.optimization_level
                },
                "order_books": order_book_engine.calculate_cross_book_metrics(),
                "timestamp": time.time()
            }
            
            return {
                "hft_system_status": status_info,
                "overall_health": "operational"
            }
            
    except Exception as e:
        logger.error(f"Error getting HFT system status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"System status retrieval failed: {str(e)}"
        )
