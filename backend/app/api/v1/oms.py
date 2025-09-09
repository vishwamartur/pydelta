"""
Order Management System (OMS) API endpoints.
Advanced order routing, execution algorithms, and portfolio management.
"""

from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from enum import Enum
import time
import logging

from app.oms.order_router import (
    smart_order_router, OrderRequest, OrderSide, OrderType, VenueType
)
from app.oms.execution_algorithms import (
    execution_algorithm_engine, AlgorithmType, TWAPParameters, 
    VWAPParameters, ImplementationShortfallParameters
)
from app.oms.market_impact import market_impact_model, ImpactModel, MarketData
from app.oms.portfolio_manager import get_portfolio_manager, PositionType, portfolio_managers

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/oms", tags=["OMS"])

# Request/Response Models
class OrderRoutingRequest(BaseModel):
    symbol: str = Field(..., description="Trading symbol")
    side: str = Field(..., description="Order side: buy/sell")
    quantity: float = Field(..., gt=0, description="Order quantity")
    order_type: str = Field(default="market", description="Order type")
    price: Optional[float] = Field(None, description="Limit price")
    urgency: float = Field(default=0.5, ge=0, le=1, description="Execution urgency")
    max_participation_rate: float = Field(default=0.1, ge=0, le=1, description="Max participation rate")
    max_slippage: float = Field(default=0.01, ge=0, description="Max allowed slippage")
    preferred_venues: List[str] = Field(default_factory=list, description="Preferred venues")
    excluded_venues: List[str] = Field(default_factory=list, description="Excluded venues")

class ExecutionAlgorithmRequest(BaseModel):
    algorithm_type: str = Field(..., description="Algorithm type: twap/vwap/implementation_shortfall")
    symbol: str = Field(..., description="Trading symbol")
    side: str = Field(..., description="Order side: buy/sell")
    quantity: float = Field(..., gt=0, description="Order quantity")
    start_time: Optional[float] = Field(None, description="Start time (timestamp)")
    end_time: Optional[float] = Field(None, description="End time (timestamp)")
    max_participation_rate: float = Field(default=0.1, description="Max participation rate")
    urgency: float = Field(default=0.5, description="Execution urgency")
    # TWAP specific
    time_slices: Optional[int] = Field(None, description="Number of time slices for TWAP")
    randomize_timing: Optional[bool] = Field(None, description="Randomize timing for TWAP")
    # VWAP specific
    volume_profile_lookback: Optional[int] = Field(None, description="Volume profile lookback days")
    adaptive_participation: Optional[bool] = Field(None, description="Adaptive participation for VWAP")
    # Implementation Shortfall specific
    risk_aversion: Optional[float] = Field(None, description="Risk aversion parameter")

class MarketImpactRequest(BaseModel):
    symbol: str = Field(..., description="Trading symbol")
    quantity: float = Field(..., gt=0, description="Order quantity")
    side: str = Field(..., description="Order side: buy/sell")
    price: float = Field(..., gt=0, description="Current price")
    volume_1h: float = Field(..., gt=0, description="1-hour volume")
    volume_24h: float = Field(..., gt=0, description="24-hour volume")
    volatility: float = Field(..., ge=0, description="Price volatility")
    model: str = Field(default="adaptive", description="Impact model to use")

class PortfolioPositionRequest(BaseModel):
    portfolio_id: str = Field(..., description="Portfolio ID")
    symbol: str = Field(..., description="Trading symbol")
    quantity: float = Field(..., description="Position quantity")
    price: float = Field(..., gt=0, description="Entry price")
    position_type: str = Field(default="long", description="Position type: long/short")

class PortfolioPriceUpdateRequest(BaseModel):
    portfolio_id: str = Field(..., description="Portfolio ID")
    price_updates: Dict[str, float] = Field(..., description="Symbol price updates")

class PortfolioTargetWeightsRequest(BaseModel):
    portfolio_id: str = Field(..., description="Portfolio ID")
    target_weights: Dict[str, float] = Field(..., description="Target portfolio weights")

# Order Routing Endpoints
@router.post("/routing/route-order")
async def route_order(request: OrderRoutingRequest):
    """Route order across optimal venues."""
    try:
        # Convert request to internal format
        order_request = OrderRequest(
            symbol=request.symbol,
            side=OrderSide.BUY if request.side.lower() == "buy" else OrderSide.SELL,
            quantity=request.quantity,
            order_type=OrderType(request.order_type.lower()),
            price=request.price,
            urgency=request.urgency,
            max_participation_rate=request.max_participation_rate,
            max_slippage=request.max_slippage,
            preferred_venues=request.preferred_venues,
            excluded_venues=request.excluded_venues
        )
        
        # Route order
        routing_plan = await smart_order_router.route_order(order_request)
        
        # Convert to response format
        segments = []
        for segment in routing_plan.segments:
            segments.append({
                "venue_id": segment.venue_id,
                "quantity": segment.quantity,
                "price": segment.price,
                "expected_fill_time": segment.expected_fill_time,
                "expected_cost": segment.expected_cost,
                "confidence": segment.confidence,
                "priority": segment.priority
            })
        
        return {
            "success": True,
            "data": {
                "order_id": routing_plan.order_id,
                "segments": segments,
                "total_expected_cost": routing_plan.total_expected_cost,
                "total_expected_time": routing_plan.total_expected_time,
                "risk_score": routing_plan.risk_score,
                "confidence": routing_plan.confidence,
                "created_at": routing_plan.created_at
            }
        }
        
    except Exception as e:
        logger.error(f"Error routing order: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/routing/venues")
async def get_available_venues():
    """Get available trading venues."""
    try:
        venues = []
        for venue in smart_order_router.venues.values():
            venues.append({
                "id": venue.id,
                "name": venue.name,
                "venue_type": venue.venue_type.value,
                "supported_symbols": venue.supported_symbols,
                "fee_rate": venue.fee_rate,
                "latency_ms": venue.latency_ms,
                "reliability_score": venue.reliability_score,
                "liquidity_score": venue.liquidity_score,
                "is_active": venue.is_active
            })
        
        return {
            "success": True,
            "data": {
                "venues": venues,
                "total_venues": len(venues),
                "active_venues": len([v for v in venues if v["is_active"]])
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting venues: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/routing/statistics")
async def get_routing_statistics():
    """Get order routing statistics."""
    try:
        stats = smart_order_router.get_routing_statistics()
        return {
            "success": True,
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Error getting routing statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Execution Algorithm Endpoints
@router.post("/execution/create-plan")
async def create_execution_plan(request: ExecutionAlgorithmRequest):
    """Create execution algorithm plan."""
    try:
        algorithm_type = AlgorithmType(request.algorithm_type.lower())
        
        # Create parameters based on algorithm type
        if algorithm_type == AlgorithmType.TWAP:
            parameters = TWAPParameters(
                start_time=request.start_time,
                end_time=request.end_time,
                max_participation_rate=request.max_participation_rate,
                urgency=request.urgency,
                time_slices=request.time_slices or 10,
                randomize_timing=request.randomize_timing or True
            )
        elif algorithm_type == AlgorithmType.VWAP:
            parameters = VWAPParameters(
                start_time=request.start_time,
                end_time=request.end_time,
                max_participation_rate=request.max_participation_rate,
                urgency=request.urgency,
                volume_profile_lookback=request.volume_profile_lookback or 20,
                adaptive_participation=request.adaptive_participation or True
            )
        elif algorithm_type == AlgorithmType.IMPLEMENTATION_SHORTFALL:
            parameters = ImplementationShortfallParameters(
                start_time=request.start_time,
                end_time=request.end_time,
                max_participation_rate=request.max_participation_rate,
                urgency=request.urgency,
                risk_aversion=request.risk_aversion or 0.5
            )
        else:
            raise ValueError(f"Unsupported algorithm type: {algorithm_type}")
        
        # Create execution plan
        plan = await execution_algorithm_engine.create_execution_plan(
            algorithm_type=algorithm_type,
            symbol=request.symbol,
            side=request.side,
            quantity=request.quantity,
            parameters=parameters
        )
        
        # Convert slices to response format
        slices = []
        for slice_obj in plan.slices:
            slices.append({
                "slice_id": slice_obj.slice_id,
                "quantity": slice_obj.quantity,
                "target_time": slice_obj.target_time,
                "price_limit": slice_obj.price_limit,
                "status": slice_obj.status.value
            })
        
        return {
            "success": True,
            "data": {
                "plan_id": plan.plan_id,
                "algorithm_type": plan.algorithm_type.value,
                "total_quantity": plan.total_quantity,
                "slices": slices,
                "status": plan.status.value,
                "created_at": plan.created_at
            }
        }
        
    except Exception as e:
        logger.error(f"Error creating execution plan: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/execution/execute-plan/{plan_id}")
async def execute_plan(plan_id: str):
    """Execute an execution plan."""
    try:
        result = await execution_algorithm_engine.execute_plan(plan_id)
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Error executing plan: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/execution/plan-status/{plan_id}")
async def get_plan_status(plan_id: str):
    """Get execution plan status."""
    try:
        status = execution_algorithm_engine.get_plan_status(plan_id)
        return {
            "success": True,
            "data": status
        }
        
    except Exception as e:
        logger.error(f"Error getting plan status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/execution/statistics")
async def get_execution_statistics():
    """Get execution algorithm statistics."""
    try:
        stats = execution_algorithm_engine.get_algorithm_statistics()
        return {
            "success": True,
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Error getting execution statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Market Impact Endpoints
@router.post("/market-impact/estimate")
async def estimate_market_impact(request: MarketImpactRequest):
    """Estimate market impact for a trade."""
    try:
        # Create market data object
        market_data = MarketData(
            symbol=request.symbol,
            price=request.price,
            bid=request.price * 0.999,  # Simplified
            ask=request.price * 1.001,  # Simplified
            spread=request.price * 0.002,
            volume_1m=request.volume_1h / 60,
            volume_1h=request.volume_1h,
            volume_24h=request.volume_24h,
            volatility=request.volatility,
            timestamp=time.time()
        )
        
        # Estimate impact
        impact_model = ImpactModel(request.model.lower())
        impact = await market_impact_model.estimate_impact(
            symbol=request.symbol,
            quantity=request.quantity,
            side=request.side,
            market_data=market_data,
            model=impact_model
        )
        
        return {
            "success": True,
            "data": {
                "temporary_impact": impact.temporary_impact,
                "permanent_impact": impact.permanent_impact,
                "total_impact": impact.total_impact,
                "impact_bps": impact.impact_bps,
                "confidence": impact.confidence,
                "model_used": impact.model_used.value,
                "market_regime": impact.market_regime.value,
                "estimated_at": impact.estimated_at
            }
        }
        
    except Exception as e:
        logger.error(f"Error estimating market impact: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/market-impact/optimize-schedule")
async def optimize_execution_schedule(
    symbol: str = Query(..., description="Trading symbol"),
    quantity: float = Query(..., gt=0, description="Total quantity"),
    side: str = Query(..., description="Order side"),
    duration_hours: float = Query(..., gt=0, description="Execution duration in hours"),
    price: float = Query(..., gt=0, description="Current price"),
    volume_1h: float = Query(..., gt=0, description="1-hour volume")
):
    """Optimize execution schedule to minimize market impact."""
    try:
        # Create market data
        market_data = MarketData(
            symbol=symbol,
            price=price,
            bid=price * 0.999,
            ask=price * 1.001,
            spread=price * 0.002,
            volume_1m=volume_1h / 60,
            volume_1h=volume_1h,
            volume_24h=volume_1h * 24,
            volatility=0.02,
            timestamp=time.time()
        )
        
        # Optimize schedule
        schedule = market_impact_model.optimize_execution_schedule(
            symbol=symbol,
            total_quantity=quantity,
            side=side,
            duration_hours=duration_hours,
            market_data=market_data
        )
        
        # Format schedule
        formatted_schedule = []
        for time_offset, slice_quantity in schedule:
            formatted_schedule.append({
                "time_offset_hours": time_offset,
                "quantity": slice_quantity,
                "percentage": slice_quantity / quantity * 100
            })
        
        return {
            "success": True,
            "data": {
                "symbol": symbol,
                "total_quantity": quantity,
                "duration_hours": duration_hours,
                "schedule": formatted_schedule,
                "total_slices": len(formatted_schedule)
            }
        }
        
    except Exception as e:
        logger.error(f"Error optimizing execution schedule: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/market-impact/statistics/{symbol}")
async def get_impact_statistics(symbol: str):
    """Get market impact statistics for a symbol."""
    try:
        stats = market_impact_model.get_impact_statistics(symbol)
        return {
            "success": True,
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Error getting impact statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Portfolio Management Endpoints
@router.post("/portfolio/add-position")
async def add_portfolio_position(request: PortfolioPositionRequest):
    """Add position to portfolio."""
    try:
        portfolio_manager = get_portfolio_manager(request.portfolio_id)
        
        position_type = PositionType.LONG if request.position_type.lower() == "long" else PositionType.SHORT
        
        result = await portfolio_manager.add_position(
            symbol=request.symbol,
            quantity=request.quantity,
            price=request.price,
            position_type=position_type
        )
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Error adding portfolio position: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/portfolio/update-prices")
async def update_portfolio_prices(request: PortfolioPriceUpdateRequest):
    """Update portfolio prices."""
    try:
        portfolio_manager = get_portfolio_manager(request.portfolio_id)
        
        result = await portfolio_manager.update_prices(request.price_updates)
        
        return {
            "success": True,
            "data": result
        }
        
    except Exception as e:
        logger.error(f"Error updating portfolio prices: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/portfolio/summary/{portfolio_id}")
async def get_portfolio_summary(portfolio_id: str):
    """Get portfolio summary."""
    try:
        portfolio_manager = get_portfolio_manager(portfolio_id)
        summary = portfolio_manager.get_portfolio_summary()
        
        return {
            "success": True,
            "data": summary
        }
        
    except Exception as e:
        logger.error(f"Error getting portfolio summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/portfolio/metrics/{portfolio_id}")
async def get_portfolio_metrics(portfolio_id: str):
    """Get portfolio performance metrics."""
    try:
        portfolio_manager = get_portfolio_manager(portfolio_id)
        metrics = await portfolio_manager.calculate_portfolio_metrics()
        
        return {
            "success": True,
            "data": {
                "total_value": metrics.total_value,
                "total_pnl": metrics.total_pnl,
                "total_return": metrics.total_return,
                "volatility": metrics.volatility,
                "sharpe_ratio": metrics.sharpe_ratio,
                "max_drawdown": metrics.max_drawdown,
                "var_95": metrics.var_95,
                "cvar_95": metrics.cvar_95,
                "beta": metrics.beta,
                "alpha": metrics.alpha,
                "information_ratio": metrics.information_ratio,
                "calmar_ratio": metrics.calmar_ratio,
                "sortino_ratio": metrics.sortino_ratio,
                "calculated_at": metrics.calculated_at
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting portfolio metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/portfolio/set-target-weights")
async def set_portfolio_target_weights(request: PortfolioTargetWeightsRequest):
    """Set portfolio target weights."""
    try:
        portfolio_manager = get_portfolio_manager(request.portfolio_id)
        portfolio_manager.set_target_weights(request.target_weights)
        
        return {
            "success": True,
            "data": {
                "portfolio_id": request.portfolio_id,
                "target_weights": request.target_weights,
                "message": "Target weights updated successfully"
            }
        }
        
    except Exception as e:
        logger.error(f"Error setting target weights: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/system/status")
async def get_oms_system_status():
    """Get OMS system status."""
    try:
        routing_stats = smart_order_router.get_routing_statistics()
        execution_stats = execution_algorithm_engine.get_algorithm_statistics()
        
        return {
            "success": True,
            "data": {
                "oms_system_status": {
                    "order_router": {
                        "total_venues": routing_stats["total_venues"],
                        "active_venues": routing_stats["active_venues"],
                        "cached_plans": routing_stats["cached_plans"]
                    },
                    "execution_engine": {
                        "available_algorithms": len(execution_stats["available_algorithms"]),
                        "active_plans": execution_stats["active_plans"],
                        "completed_plans": execution_stats["completed_plans"]
                    },
                    "portfolio_manager": {
                        "active_portfolios": len(portfolio_managers)
                    }
                },
                "overall_health": "operational"
            },
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Error getting OMS system status: {e}")
        raise HTTPException(status_code=500, detail=str(e))
