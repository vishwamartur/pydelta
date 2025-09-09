"""
Risk Management API endpoints for advanced trading features.
"""
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from decimal import Decimal

from app.core.database import get_db
from app.services.env_auth_service import get_current_user
from app.services.risk_management_service import risk_management_service
from app.db.models import RiskManagementRule, RiskProfile
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()


# Pydantic Models
class ScaledProfitTarget(BaseModel):
    percentage: int = Field(..., ge=1, le=100, description="Percentage of position to close")
    profit_target: Decimal = Field(..., gt=0, description="Profit target percentage")


class RiskRuleCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    
    # Take Profit/Stop Loss
    take_profit_enabled: bool = False
    take_profit_percentage: Optional[Decimal] = Field(None, gt=0, le=100)
    take_profit_absolute: Optional[Decimal] = Field(None, gt=0)
    
    stop_loss_enabled: bool = False
    stop_loss_percentage: Optional[Decimal] = Field(None, gt=0, le=100)
    stop_loss_absolute: Optional[Decimal] = Field(None, gt=0)
    
    # Trailing Stop
    trailing_stop_enabled: bool = False
    trailing_stop_percentage: Optional[Decimal] = Field(None, gt=0, le=100)
    trailing_stop_atr_multiplier: Optional[Decimal] = Field(None, gt=0)
    
    # Scaled Profit Taking
    scaled_profit_enabled: bool = False
    scaled_profit_config: Optional[List[ScaledProfitTarget]] = None
    
    # Volatility-Based Adjustments
    volatility_adjustment_enabled: bool = False
    atr_period: Optional[int] = Field(14, ge=5, le=50)
    atr_multiplier_sl: Optional[Decimal] = Field(2.0, gt=0)
    atr_multiplier_tp: Optional[Decimal] = Field(3.0, gt=0)
    
    # Risk Profile
    risk_profile: RiskProfile = RiskProfile.BALANCED
    max_position_size: Optional[Decimal] = Field(None, gt=0)
    max_daily_loss: Optional[Decimal] = Field(None, gt=0)


class RiskRuleResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    risk_profile: RiskProfile
    take_profit_enabled: bool
    stop_loss_enabled: bool
    trailing_stop_enabled: bool
    scaled_profit_enabled: bool
    volatility_adjustment_enabled: bool
    is_active: bool
    created_at: str
    
    class Config:
        from_attributes = True


class PositionLevelsRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    entry_price: float = Field(..., gt=0)
    side: str = Field(..., pattern="^(buy|sell)$")
    risk_rule_id: int


class PositionLevelsResponse(BaseModel):
    symbol: str
    entry_price: float
    side: str
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    scaled_targets: Optional[List[Dict[str, Any]]] = None


@router.post("/rules", response_model=RiskRuleResponse)
async def create_risk_rule(
    rule_data: RiskRuleCreate,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create a new risk management rule."""
    try:
        # Convert Pydantic model to dict
        rule_dict = rule_data.dict()
        
        # Convert scaled profit config if present
        if rule_dict.get("scaled_profit_config"):
            rule_dict["scaled_profit_config"] = [
                target.dict() for target in rule_data.scaled_profit_config
            ]
        
        risk_rule = risk_management_service.create_risk_rule(db, rule_dict)
        
        return RiskRuleResponse(
            id=risk_rule.id,
            name=risk_rule.name,
            description=risk_rule.description,
            risk_profile=risk_rule.risk_profile,
            take_profit_enabled=risk_rule.take_profit_enabled,
            stop_loss_enabled=risk_rule.stop_loss_enabled,
            trailing_stop_enabled=risk_rule.trailing_stop_enabled,
            scaled_profit_enabled=risk_rule.scaled_profit_enabled,
            volatility_adjustment_enabled=risk_rule.volatility_adjustment_enabled,
            is_active=risk_rule.is_active,
            created_at=risk_rule.created_at.isoformat()
        )
        
    except Exception as e:
        logger.error(f"Failed to create risk rule: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create risk rule: {str(e)}"
        )


@router.get("/rules", response_model=List[RiskRuleResponse])
async def get_risk_rules(
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get all risk management rules."""
    try:
        rules = db.query(RiskManagementRule).filter(
            RiskManagementRule.is_active == True
        ).all()

        return [
            RiskRuleResponse(
                id=rule.id,
                name=rule.name,
                description=rule.description,
                risk_profile=rule.risk_profile,
                take_profit_enabled=rule.take_profit_enabled,
                stop_loss_enabled=rule.stop_loss_enabled,
                trailing_stop_enabled=rule.trailing_stop_enabled,
                scaled_profit_enabled=rule.scaled_profit_enabled,
                volatility_adjustment_enabled=rule.volatility_adjustment_enabled,
                is_active=rule.is_active,
                created_at=rule.created_at.isoformat()
            )
            for rule in rules
        ]

    except Exception as e:
        logger.error(f"Failed to get risk rules: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve risk rules"
        )


@router.get("/templates")
async def get_strategy_templates(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get predefined risk management strategy templates."""
    try:
        templates = risk_management_service.get_strategy_templates()
        return {
            "templates": templates,
            "message": "Risk management strategy templates"
        }
        
    except Exception as e:
        logger.error(f"Failed to get strategy templates: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve strategy templates"
        )


@router.post("/calculate-levels", response_model=PositionLevelsResponse)
async def calculate_position_levels(
    request: PositionLevelsRequest,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Calculate take profit and stop loss levels for a position."""
    try:
        # Get risk rule
        risk_rule = db.query(RiskManagementRule).filter(
            RiskManagementRule.id == request.risk_rule_id,
            RiskManagementRule.is_active == True
        ).first()

        if not risk_rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Risk management rule not found"
            )

        # Calculate levels
        levels = await risk_management_service.calculate_position_levels(
            symbol=request.symbol,
            entry_price=request.entry_price,
            side=request.side,
            risk_rule=risk_rule,
            db=db
        )

        return PositionLevelsResponse(
            symbol=request.symbol,
            entry_price=request.entry_price,
            side=request.side,
            stop_loss=levels.get("stop_loss"),
            take_profit=levels.get("take_profit"),
            scaled_targets=levels.get("scaled_targets")
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to calculate position levels: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to calculate position levels: {str(e)}"
        )


@router.get("/trailing-stops")
async def get_active_trailing_stops(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get all active trailing stops."""
    try:
        return {
            "active_trailing_stops": risk_management_service.active_trailing_stops,
            "count": len(risk_management_service.active_trailing_stops)
        }
        
    except Exception as e:
        logger.error(f"Failed to get trailing stops: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve trailing stops"
        )


@router.delete("/rules/{rule_id}")
async def delete_risk_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Delete (deactivate) a risk management rule."""
    try:
        risk_rule = db.query(RiskManagementRule).filter(
            RiskManagementRule.id == rule_id
        ).first()
        
        if not risk_rule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Risk management rule not found"
            )
        
        # Soft delete by setting is_active to False
        risk_rule.is_active = False
        db.commit()
        
        return {"message": f"Risk management rule {rule_id} deactivated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete risk rule: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete risk rule"
        )
