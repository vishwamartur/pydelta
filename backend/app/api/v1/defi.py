"""
DeFi API endpoints for yield optimization and protocol management.
"""
from fastapi import APIRouter, HTTPException, Depends, Query, Body
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import time

from app.defi.protocols import defi_protocol_manager, ChainType
from app.defi.amm import amm_engine, AMMType
from app.defi.liquidity import liquidity_analyzer, LiquidityStrategy
from app.defi.yield_farming import yield_farming_optimizer, YieldStrategy, RiskLevel
from app.defi.arbitrage import cross_chain_arbitrage, ArbitrageType
from app.defi.risk_assessment import defi_risk_assessment, RiskCategory

router = APIRouter(prefix="/defi", tags=["DeFi"])


# Request/Response Models
class ProtocolUpdateRequest(BaseModel):
    protocol_name: Optional[str] = None


class YieldOpportunityFilters(BaseModel):
    min_apy: float = Field(default=5.0, ge=0, le=1000)
    max_risk_level: str = Field(default="high")
    chains: Optional[List[str]] = None
    protocols: Optional[List[str]] = None
    strategy_types: Optional[List[str]] = None


class OptimalAllocationRequest(BaseModel):
    total_capital_usd: float = Field(..., gt=0, le=10000000)
    risk_tolerance: float = Field(default=0.5, ge=0, le=1)


class LiquidityPositionRequest(BaseModel):
    pool_id: str
    token0_amount: float = Field(..., gt=0)
    token1_amount: float = Field(..., gt=0)
    strategy: str = Field(default="passive")
    price_range: Optional[List[float]] = None


class YieldPositionRequest(BaseModel):
    opportunity_id: str
    amount_usd: float = Field(..., gt=0)


class ArbitrageFilters(BaseModel):
    min_profit_percentage: float = Field(default=2.0, ge=0, le=100)


class RiskAssessmentRequest(BaseModel):
    protocol_name: str
    additional_data: Optional[Dict[str, Any]] = None


# Protocol Management Endpoints
@router.get("/protocols/overview")
async def get_defi_market_overview():
    """Get comprehensive DeFi market overview."""
    try:
        overview = await defi_protocol_manager.get_defi_market_overview()
        return {
            "success": True,
            "data": overview,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting market overview: {str(e)}")


@router.post("/protocols/update")
async def update_protocol_data(request: ProtocolUpdateRequest):
    """Update protocol data from external sources."""
    try:
        await defi_protocol_manager.update_protocol_data(request.protocol_name)
        return {
            "success": True,
            "message": f"Protocol data updated for {request.protocol_name or 'all protocols'}",
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating protocol data: {str(e)}")


@router.get("/protocols/yield-opportunities")
async def get_yield_opportunities(
    min_apy: float = Query(default=5.0, ge=0, le=1000),
    min_tvl: float = Query(default=1000000, ge=0)
):
    """Get yield farming opportunities."""
    try:
        opportunities = await defi_protocol_manager.get_yield_opportunities(min_apy, min_tvl)
        return {
            "success": True,
            "data": {
                "opportunities": opportunities,
                "total_count": len(opportunities),
                "filters_applied": {
                    "min_apy": min_apy,
                    "min_tvl": min_tvl
                }
            },
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting yield opportunities: {str(e)}")


@router.get("/protocols/statistics")
async def get_protocol_statistics():
    """Get comprehensive protocol statistics."""
    try:
        stats = defi_protocol_manager.get_protocol_statistics()
        return {
            "success": True,
            "data": stats,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting protocol statistics: {str(e)}")


# AMM and Liquidity Endpoints
@router.get("/amm/pools/statistics")
async def get_amm_pool_statistics():
    """Get AMM pool statistics."""
    try:
        stats = amm_engine.get_pool_statistics()
        return {
            "success": True,
            "data": stats,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting pool statistics: {str(e)}")


@router.get("/amm/pools/{pool_id}/metrics")
async def get_pool_metrics(pool_id: str):
    """Get detailed metrics for a specific pool."""
    try:
        metrics = amm_engine.calculate_pool_metrics(pool_id)
        if not metrics:
            raise HTTPException(status_code=404, detail="Pool not found")
        
        return {
            "success": True,
            "data": metrics,
            "timestamp": time.time()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting pool metrics: {str(e)}")


@router.get("/amm/arbitrage")
async def find_arbitrage_opportunities(
    min_profit: float = Query(default=1.0, ge=0, le=100)
):
    """Find arbitrage opportunities across AMM pools."""
    try:
        opportunities = amm_engine.find_all_arbitrage_opportunities(min_profit)
        return {
            "success": True,
            "data": {
                "opportunities": opportunities,
                "total_count": len(opportunities),
                "min_profit_threshold": min_profit
            },
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error finding arbitrage opportunities: {str(e)}")


@router.post("/amm/pools/{pool_id}/simulate-lp")
async def simulate_liquidity_provision(
    pool_id: str,
    token0_amount: float = Body(..., gt=0),
    token1_amount: float = Body(..., gt=0),
    days: int = Body(default=30, ge=1, le=365)
):
    """Simulate liquidity provision returns."""
    try:
        simulation = amm_engine.simulate_liquidity_provision(pool_id, token0_amount, token1_amount, days)
        return {
            "success": True,
            "data": simulation,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error simulating liquidity provision: {str(e)}")


# Liquidity Analysis Endpoints
@router.post("/liquidity/create-position")
async def create_liquidity_position(request: LiquidityPositionRequest):
    """Create a new liquidity position."""
    try:
        # Get pool
        pool = amm_engine.get_pool(request.pool_id)
        if not pool:
            raise HTTPException(status_code=404, detail="Pool not found")
        
        # Parse strategy
        try:
            strategy = LiquidityStrategy(request.strategy)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid strategy")
        
        # Parse price range
        price_range = None
        if request.price_range and len(request.price_range) == 2:
            price_range = tuple(request.price_range)
        
        position = liquidity_analyzer.create_liquidity_position(
            pool, request.token0_amount, request.token1_amount, strategy, price_range
        )
        
        return {
            "success": True,
            "data": {
                "position_id": position.position_id,
                "pool": position.pool.pair_symbol,
                "strategy": position.strategy.value,
                "initial_value_usd": position.initial_value_usd,
                "lp_tokens": position.lp_tokens
            },
            "timestamp": time.time()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating liquidity position: {str(e)}")


@router.get("/liquidity/positions/summary")
async def get_liquidity_position_summary():
    """Get summary of all liquidity positions."""
    try:
        summary = liquidity_analyzer.get_position_summary()
        return {
            "success": True,
            "data": summary,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting position summary: {str(e)}")


@router.post("/liquidity/generate-report")
async def generate_liquidity_report(pool_ids: Optional[List[str]] = Body(default=None)):
    """Generate comprehensive liquidity analysis report."""
    try:
        report = liquidity_analyzer.generate_liquidity_report(pool_ids)
        return {
            "success": True,
            "data": report,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating liquidity report: {str(e)}")


# Yield Farming Endpoints
@router.post("/yield/discover-opportunities")
async def discover_yield_opportunities(filters: YieldOpportunityFilters):
    """Discover yield farming opportunities with filters."""
    try:
        # Convert string enums
        filter_dict = filters.dict()
        if filter_dict.get('max_risk_level'):
            try:
                filter_dict['max_risk_level'] = RiskLevel(filter_dict['max_risk_level'])
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid risk level")
        
        if filter_dict.get('strategy_types'):
            try:
                filter_dict['strategy_types'] = [YieldStrategy(st) for st in filter_dict['strategy_types']]
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid strategy type")
        
        opportunities = await yield_farming_optimizer.discover_opportunities(filter_dict)
        
        return {
            "success": True,
            "data": {
                "opportunities": [
                    {
                        "opportunity_id": opp.opportunity_id,
                        "protocol": opp.protocol,
                        "chain": opp.chain.value,
                        "strategy_type": opp.strategy_type.value,
                        "assets": opp.asset_symbols,
                        "total_apy": opp.total_apy,
                        "risk_adjusted_apy": opp.risk_adjusted_apy,
                        "risk_level": opp.risk_level.value,
                        "tvl_usd": opp.tvl_usd,
                        "minimum_deposit": opp.minimum_deposit
                    }
                    for opp in opportunities
                ],
                "total_count": len(opportunities),
                "filters_applied": filters.dict()
            },
            "timestamp": time.time()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error discovering opportunities: {str(e)}")


@router.post("/yield/optimal-allocation")
async def find_optimal_allocation(request: OptimalAllocationRequest):
    """Find optimal capital allocation across yield opportunities."""
    try:
        allocation = yield_farming_optimizer.optimizer.find_optimal_allocation(
            request.total_capital_usd, request.risk_tolerance
        )
        
        return {
            "success": True,
            "data": allocation,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error finding optimal allocation: {str(e)}")


@router.post("/yield/create-position")
async def create_yield_position(request: YieldPositionRequest):
    """Create a new yield farming position."""
    try:
        position = yield_farming_optimizer.create_yield_position(
            request.opportunity_id, request.amount_usd
        )
        
        if not position:
            raise HTTPException(status_code=400, detail="Failed to create position")
        
        return {
            "success": True,
            "data": {
                "position_id": position.position_id,
                "opportunity": {
                    "protocol": position.opportunity.protocol,
                    "strategy": position.opportunity.strategy_type.value,
                    "total_apy": position.opportunity.total_apy
                },
                "deposited_amount": position.deposited_amount,
                "deposited_value_usd": position.deposited_value_usd,
                "auto_compound_enabled": position.auto_compound_enabled
            },
            "timestamp": time.time()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating yield position: {str(e)}")


@router.get("/yield/portfolio/summary")
async def get_yield_portfolio_summary():
    """Get yield farming portfolio summary."""
    try:
        summary = yield_farming_optimizer.get_portfolio_summary()
        return {
            "success": True,
            "data": summary,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting portfolio summary: {str(e)}")


@router.post("/yield/generate-report")
async def generate_yield_report():
    """Generate comprehensive yield farming report."""
    try:
        report = yield_farming_optimizer.generate_yield_report()
        return {
            "success": True,
            "data": report,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating yield report: {str(e)}")


# Cross-Chain Arbitrage Endpoints
@router.post("/arbitrage/scan-opportunities")
async def scan_arbitrage_opportunities(filters: ArbitrageFilters):
    """Scan for cross-chain arbitrage opportunities."""
    try:
        # Get pools from AMM engine
        pools = list(amm_engine.pools.values())
        
        opportunities = cross_chain_arbitrage.scan_arbitrage_opportunities(
            pools, filters.min_profit_percentage
        )
        
        return {
            "success": True,
            "data": {
                "opportunities": [
                    {
                        "opportunity_id": opp.opportunity_id,
                        "arbitrage_type": opp.arbitrage_type.value,
                        "asset": opp.asset_symbol,
                        "source_chain": opp.source_chain.value,
                        "target_chain": opp.target_chain.value,
                        "source_protocol": opp.source_protocol,
                        "target_protocol": opp.target_protocol,
                        "price_difference_percentage": opp.price_difference_percentage,
                        "estimated_profit": opp.estimated_profit,
                        "net_profit": opp.net_profit,
                        "net_profit_percentage": opp.net_profit_percentage,
                        "execution_time_estimate": opp.execution_time_estimate,
                        "risk_score": opp.risk_score
                    }
                    for opp in opportunities
                ],
                "total_count": len(opportunities),
                "filters_applied": filters.dict()
            },
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error scanning arbitrage opportunities: {str(e)}")


@router.get("/arbitrage/summary")
async def get_arbitrage_summary():
    """Get arbitrage opportunities summary."""
    try:
        summary = cross_chain_arbitrage.get_opportunity_summary()
        return {
            "success": True,
            "data": summary,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting arbitrage summary: {str(e)}")


# Risk Assessment Endpoints
@router.post("/risk/assess-protocol")
async def assess_protocol_risk(request: RiskAssessmentRequest):
    """Perform comprehensive protocol risk assessment."""
    try:
        # Get protocol info
        protocol = defi_protocol_manager.get_protocol_info(request.protocol_name)
        if not protocol:
            raise HTTPException(status_code=404, detail="Protocol not found")
        
        # Get relevant pools
        pools = [pool for pool in amm_engine.pools.values() 
                if pool.protocol.lower() == request.protocol_name.lower()]
        
        assessment = defi_risk_assessment.assess_protocol_risk(
            protocol, pools, request.additional_data
        )
        
        return {
            "success": True,
            "data": {
                "protocol_name": assessment.protocol_name,
                "chain": assessment.chain.value,
                "overall_risk_score": assessment.overall_risk_score,
                "risk_level": assessment.risk_level.value,
                "risk_grade": assessment.risk_grade,
                "risk_breakdown": {
                    "smart_contract_risk": assessment.smart_contract_risk,
                    "liquidity_risk": assessment.liquidity_risk,
                    "market_risk": assessment.market_risk,
                    "operational_risk": assessment.operational_risk,
                    "regulatory_risk": assessment.regulatory_risk,
                    "technical_risk": assessment.technical_risk,
                    "counterparty_risk": assessment.counterparty_risk
                },
                "risk_factors": [
                    {
                        "factor_id": factor.factor_id,
                        "category": factor.category.value,
                        "name": factor.name,
                        "description": factor.description,
                        "risk_score": factor.risk_score,
                        "mitigation_strategies": factor.mitigation_strategies
                    }
                    for factor in assessment.risk_factors
                ],
                "assessment_timestamp": assessment.assessment_timestamp
            },
            "timestamp": time.time()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error assessing protocol risk: {str(e)}")


@router.post("/risk/compare-protocols")
async def compare_protocol_risks(protocol_names: List[str] = Body(...)):
    """Compare risk assessments across multiple protocols."""
    try:
        comparison = defi_risk_assessment.compare_protocol_risks(protocol_names)
        return {
            "success": True,
            "data": comparison,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error comparing protocol risks: {str(e)}")


@router.get("/risk/summary")
async def get_risk_summary():
    """Get summary of all risk assessments."""
    try:
        summary = defi_risk_assessment.get_risk_summary()
        return {
            "success": True,
            "data": summary,
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting risk summary: {str(e)}")


# System Status Endpoint
@router.get("/system/status")
async def get_defi_system_status():
    """Get overall DeFi system status."""
    try:
        return {
            "success": True,
            "data": {
                "defi_system_status": {
                    "protocol_manager": {
                        "total_protocols": len(defi_protocol_manager.protocols),
                        "supported_chains": len(defi_protocol_manager.get_supported_chains()),
                        "last_update": time.time()
                    },
                    "amm_engine": {
                        "total_pools": len(amm_engine.pools),
                        "active_pools": len([p for p in amm_engine.pools.values() if p.is_active]),
                        "arbitrage_opportunities": len(amm_engine.find_all_arbitrage_opportunities())
                    },
                    "liquidity_analyzer": {
                        "total_positions": len(liquidity_analyzer.positions),
                        "active_positions": len([p for p in liquidity_analyzer.positions.values() if p.is_active])
                    },
                    "yield_optimizer": {
                        "total_opportunities": len(yield_farming_optimizer.scanner.opportunities),
                        "total_positions": len(yield_farming_optimizer.positions),
                        "active_positions": len([p for p in yield_farming_optimizer.positions.values() if p.is_active])
                    },
                    "arbitrage_engine": {
                        "total_opportunities": len(cross_chain_arbitrage.opportunities),
                        "executable_opportunities": len([o for o in cross_chain_arbitrage.opportunities.values() if o.is_executable])
                    },
                    "risk_assessment": {
                        "total_assessments": len(defi_risk_assessment.assessments),
                        "protocols_assessed": list(defi_risk_assessment.assessments.keys())
                    }
                },
                "overall_health": "operational"
            },
            "timestamp": time.time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting system status: {str(e)}")
