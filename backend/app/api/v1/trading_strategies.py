"""
Trading Strategy API endpoints for autonomous trading and strategy management.
"""
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from decimal import Decimal

from app.core.database import get_db
from app.services.env_auth_service import get_current_user
from app.services.trading_strategy_service import trading_strategy_service
from app.db.models import TradingStrategy, StrategyType, StrategyStatus, StrategyPerformance
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()


# Pydantic Models
class StrategyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    strategy_type: StrategyType
    config: Dict[str, Any] = Field(default_factory=dict)
    symbols: List[str] = Field(default_factory=list)
    risk_rule_id: Optional[int] = None
    is_autonomous: bool = False
    auto_start_time: Optional[str] = Field(None, pattern="^([0-1]?[0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]$")
    auto_stop_time: Optional[str] = Field(None, pattern="^([0-1]?[0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]$")


class StrategyResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    strategy_type: StrategyType
    status: StrategyStatus
    config: Dict[str, Any]
    symbols: List[str]
    risk_rule_id: Optional[int]
    is_autonomous: bool
    total_trades: int
    winning_trades: int
    losing_trades: int
    total_pnl: Decimal
    win_rate: float
    created_at: str
    
    class Config:
        from_attributes = True


class StrategyUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[StrategyStatus] = None
    config: Optional[Dict[str, Any]] = None
    symbols: Optional[List[str]] = None
    is_autonomous: Optional[bool] = None


class MarketAnalysisRequest(BaseModel):
    symbol: str = Field(..., min_length=1)


class TradingSignal(BaseModel):
    symbol: str
    side: str = Field(..., pattern="^(buy|sell)$")
    quantity: float = Field(..., gt=0)
    order_type: str = Field(default="market", pattern="^(market|limit)$")
    price: Optional[float] = Field(None, gt=0)
    strategy_id: int


@router.post("/strategies", response_model=StrategyResponse)
async def create_strategy(
    strategy_data: StrategyCreate,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create a new trading strategy."""
    try:
        strategy_dict = strategy_data.dict()
        strategy = trading_strategy_service.create_strategy(db, strategy_dict)

        win_rate = 0.0
        if strategy.total_trades > 0:
            win_rate = (strategy.winning_trades / strategy.total_trades) * 100

        return StrategyResponse(
            id=strategy.id,
            name=strategy.name,
            description=strategy.description,
            strategy_type=strategy.strategy_type,
            status=strategy.status,
            config=strategy.config or {},
            symbols=strategy.symbols or [],
            risk_rule_id=strategy.risk_rule_id,
            is_autonomous=strategy.is_autonomous,
            total_trades=strategy.total_trades,
            winning_trades=strategy.winning_trades,
            losing_trades=strategy.losing_trades,
            total_pnl=strategy.total_pnl,
            win_rate=win_rate,
            created_at=strategy.created_at.isoformat()
        )

    except Exception as e:
        logger.error(f"Failed to create strategy: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create strategy: {str(e)}"
        )


@router.get("/strategies", response_model=List[StrategyResponse])
async def get_strategies(
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get all trading strategies."""
    try:
        strategies = db.query(TradingStrategy).filter(
            TradingStrategy.is_active == True
        ).all()
        
        result = []
        for strategy in strategies:
            win_rate = 0.0
            if strategy.total_trades > 0:
                win_rate = (strategy.winning_trades / strategy.total_trades) * 100
            
            result.append(StrategyResponse(
                id=strategy.id,
                name=strategy.name,
                description=strategy.description,
                strategy_type=strategy.strategy_type,
                status=strategy.status,
                config=strategy.config or {},
                symbols=strategy.symbols or [],
                risk_rule_id=strategy.risk_rule_id,
                is_autonomous=strategy.is_autonomous,
                total_trades=strategy.total_trades,
                winning_trades=strategy.winning_trades,
                losing_trades=strategy.losing_trades,
                total_pnl=strategy.total_pnl,
                win_rate=win_rate,
                created_at=strategy.created_at.isoformat()
            ))
        
        return result
        
    except Exception as e:
        logger.error(f"Failed to get strategies: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve strategies"
        )


@router.get("/templates")
async def get_strategy_templates(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get predefined strategy templates."""
    try:
        templates = trading_strategy_service.get_strategy_templates()
        return {
            "templates": templates,
            "message": "Trading strategy templates"
        }

    except Exception as e:
        logger.error(f"Failed to get strategy templates: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve strategy templates"
        )


@router.post("/market-analysis")
async def analyze_market_conditions(
    request: MarketAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Analyze market conditions for a symbol."""
    try:
        analysis = await trading_strategy_service.analyze_market_conditions(
            request.symbol, db
        )
        
        return {
            "analysis": analysis,
            "message": f"Market analysis for {request.symbol}"
        }
        
    except Exception as e:
        logger.error(f"Failed to analyze market conditions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze market conditions: {str(e)}"
        )


@router.post("/execute-signal")
async def execute_trading_signal(
    signal: TradingSignal,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Execute a trading signal."""
    try:
        # Get strategy
        strategy = db.query(TradingStrategy).filter(
            TradingStrategy.id == signal.strategy_id,
            TradingStrategy.is_active == True
        ).first()

        if not strategy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Strategy not found"
            )

        # Execute signal
        result = await trading_strategy_service.execute_strategy_signal(
            strategy, signal.dict(), db
        )

        if result and result.get("success"):
            return {
                "success": True,
                "order_id": result.get("order_id"),
                "message": "Trading signal executed successfully"
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to execute trading signal"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to execute trading signal: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute trading signal: {str(e)}"
        )


@router.put("/strategies/{strategy_id}", response_model=StrategyResponse)
async def update_strategy(
    strategy_id: int,
    update_data: StrategyUpdate,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update a trading strategy."""
    try:
        strategy = db.query(TradingStrategy).filter(
            TradingStrategy.id == strategy_id
        ).first()
        
        if not strategy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Strategy not found"
            )
        
        # Update fields
        update_dict = update_data.dict(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(strategy, field, value)
        
        db.commit()
        db.refresh(strategy)
        
        win_rate = 0.0
        if strategy.total_trades > 0:
            win_rate = (strategy.winning_trades / strategy.total_trades) * 100
        
        return StrategyResponse(
            id=strategy.id,
            name=strategy.name,
            description=strategy.description,
            strategy_type=strategy.strategy_type,
            status=strategy.status,
            config=strategy.config or {},
            symbols=strategy.symbols or [],
            risk_rule_id=strategy.risk_rule_id,
            is_autonomous=strategy.is_autonomous,
            total_trades=strategy.total_trades,
            winning_trades=strategy.winning_trades,
            losing_trades=strategy.losing_trades,
            total_pnl=strategy.total_pnl,
            win_rate=win_rate,
            created_at=strategy.created_at.isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update strategy: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update strategy"
        )


@router.get("/strategies/{strategy_id}/performance")
async def get_strategy_performance(
    strategy_id: int,
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get performance history for a strategy."""
    try:
        from datetime import datetime, timedelta
        
        start_date = datetime.now() - timedelta(days=days)
        
        performance_records = db.query(StrategyPerformance).filter(
            StrategyPerformance.strategy_id == strategy_id,
            StrategyPerformance.date >= start_date
        ).order_by(StrategyPerformance.date.desc()).all()
        
        return {
            "strategy_id": strategy_id,
            "performance_records": [
                {
                    "date": record.date.isoformat(),
                    "trades_count": record.trades_count,
                    "winning_trades": record.winning_trades,
                    "losing_trades": record.losing_trades,
                    "daily_pnl": float(record.daily_pnl),
                    "daily_return_percentage": float(record.daily_return_percentage or 0),
                    "win_rate": float(record.win_rate or 0),
                    "sharpe_ratio": float(record.sharpe_ratio or 0)
                }
                for record in performance_records
            ],
            "total_records": len(performance_records)
        }
        
    except Exception as e:
        logger.error(f"Failed to get strategy performance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve strategy performance"
        )
