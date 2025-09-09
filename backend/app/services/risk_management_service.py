"""
Advanced Risk Management Service for Delta Exchange Trading Platform.
Implements Take Profit, Stop Loss, Trailing Stops, and Scaled Profit Taking.
"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from decimal import Decimal
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.db.models import (
    RiskManagementRule, TradingStrategy, StrategyPerformance,
    RiskProfile, Order, Position, Trade, MarketData
)
from app.services.delta_exchange_service import DeltaExchangeService
from app.services.env_auth_service import get_delta_credentials
import structlog

logger = structlog.get_logger(__name__)


class ATRCalculator:
    """Average True Range calculator for volatility-based risk management."""
    
    @staticmethod
    def calculate_atr(high_prices: List[float], low_prices: List[float], 
                     close_prices: List[float], period: int = 14) -> float:
        """Calculate Average True Range."""
        if len(high_prices) < period + 1:
            return 0.0
        
        true_ranges = []
        for i in range(1, len(high_prices)):
            tr1 = high_prices[i] - low_prices[i]
            tr2 = abs(high_prices[i] - close_prices[i-1])
            tr3 = abs(low_prices[i] - close_prices[i-1])
            true_ranges.append(max(tr1, tr2, tr3))
        
        return np.mean(true_ranges[-period:]) if true_ranges else 0.0


class RiskManagementService:
    """Advanced Risk Management Service."""
    
    def __init__(self):
        self.delta_service = None
        self.active_trailing_stops: Dict[str, Dict] = {}
        self.scaled_profit_targets: Dict[str, List[Dict]] = {}
        
    async def initialize(self):
        """Initialize the risk management service."""
        credentials = get_delta_credentials()
        if credentials:
            self.delta_service = DeltaExchangeService(
                api_key=credentials["api_key"],
                api_secret=credentials["api_secret"]
            )
        
    def create_risk_rule(self, db: Session, rule_data: Dict[str, Any]) -> RiskManagementRule:
        """Create a new risk management rule."""
        try:
            # Validate scaled profit configuration
            if rule_data.get("scaled_profit_enabled") and rule_data.get("scaled_profit_config"):
                self._validate_scaled_profit_config(rule_data["scaled_profit_config"])
            
            risk_rule = RiskManagementRule(**rule_data)
            db.add(risk_rule)
            db.commit()
            db.refresh(risk_rule)
            
            logger.info(f"Created risk management rule: {risk_rule.name}")
            return risk_rule
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create risk rule: {e}")
            raise
    
    def get_strategy_templates(self) -> Dict[str, Dict]:
        """Get predefined strategy templates for different risk profiles."""
        return {
            "conservative": {
                "name": "Conservative Strategy",
                "description": "Tight stops, small positions, capital preservation focus",
                "take_profit_percentage": Decimal("1.5"),
                "stop_loss_percentage": Decimal("0.75"),
                "trailing_stop_enabled": True,
                "trailing_stop_percentage": Decimal("0.5"),
                "max_position_size": Decimal("100.0"),
                "max_daily_loss": Decimal("50.0"),
                "atr_multiplier_sl": Decimal("1.5"),
                "atr_multiplier_tp": Decimal("2.0"),
                "scaled_profit_config": [
                    {"percentage": 50, "profit_target": Decimal("1.0")},
                    {"percentage": 30, "profit_target": Decimal("1.5")},
                    {"percentage": 20, "profit_target": Decimal("2.0")}
                ]
            },
            "balanced": {
                "name": "Balanced Strategy",
                "description": "Moderate risk/reward, balanced approach",
                "take_profit_percentage": Decimal("3.0"),
                "stop_loss_percentage": Decimal("1.5"),
                "trailing_stop_enabled": True,
                "trailing_stop_percentage": Decimal("1.0"),
                "max_position_size": Decimal("500.0"),
                "max_daily_loss": Decimal("200.0"),
                "atr_multiplier_sl": Decimal("2.0"),
                "atr_multiplier_tp": Decimal("3.0"),
                "scaled_profit_config": [
                    {"percentage": 25, "profit_target": Decimal("2.0")},
                    {"percentage": 50, "profit_target": Decimal("5.0")},
                    {"percentage": 25, "profit_target": Decimal("10.0")}
                ]
            },
            "aggressive": {
                "name": "Aggressive Strategy",
                "description": "Wider stops, larger positions, high growth potential",
                "take_profit_percentage": Decimal("5.0"),
                "stop_loss_percentage": Decimal("2.5"),
                "trailing_stop_enabled": True,
                "trailing_stop_percentage": Decimal("1.5"),
                "max_position_size": Decimal("1000.0"),
                "max_daily_loss": Decimal("500.0"),
                "atr_multiplier_sl": Decimal("2.5"),
                "atr_multiplier_tp": Decimal("4.0"),
                "scaled_profit_config": [
                    {"percentage": 20, "profit_target": Decimal("3.0")},
                    {"percentage": 30, "profit_target": Decimal("7.0")},
                    {"percentage": 30, "profit_target": Decimal("12.0")},
                    {"percentage": 20, "profit_target": Decimal("20.0")}
                ]
            }
        }
    
    async def calculate_position_levels(self, symbol: str, entry_price: float, 
                                      side: str, risk_rule: RiskManagementRule,
                                      db: Session) -> Dict[str, float]:
        """Calculate take profit and stop loss levels for a position."""
        try:
            levels = {}
            
            # Get current ATR if volatility adjustment is enabled
            atr_value = 0.0
            if risk_rule.volatility_adjustment_enabled:
                atr_value = await self._get_atr_value(symbol, risk_rule.atr_period, db)
            
            # Calculate Stop Loss
            if risk_rule.stop_loss_enabled:
                if risk_rule.volatility_adjustment_enabled and atr_value > 0:
                    # ATR-based stop loss
                    sl_distance = atr_value * float(risk_rule.atr_multiplier_sl)
                    if side.lower() == "buy":
                        levels["stop_loss"] = entry_price - sl_distance
                    else:
                        levels["stop_loss"] = entry_price + sl_distance
                elif risk_rule.stop_loss_percentage:
                    # Percentage-based stop loss
                    sl_pct = float(risk_rule.stop_loss_percentage) / 100
                    if side.lower() == "buy":
                        levels["stop_loss"] = entry_price * (1 - sl_pct)
                    else:
                        levels["stop_loss"] = entry_price * (1 + sl_pct)
                elif risk_rule.stop_loss_absolute:
                    # Absolute value stop loss
                    if side.lower() == "buy":
                        levels["stop_loss"] = entry_price - float(risk_rule.stop_loss_absolute)
                    else:
                        levels["stop_loss"] = entry_price + float(risk_rule.stop_loss_absolute)
            
            # Calculate Take Profit
            if risk_rule.take_profit_enabled:
                if risk_rule.volatility_adjustment_enabled and atr_value > 0:
                    # ATR-based take profit
                    tp_distance = atr_value * float(risk_rule.atr_multiplier_tp)
                    if side.lower() == "buy":
                        levels["take_profit"] = entry_price + tp_distance
                    else:
                        levels["take_profit"] = entry_price - tp_distance
                elif risk_rule.take_profit_percentage:
                    # Percentage-based take profit
                    tp_pct = float(risk_rule.take_profit_percentage) / 100
                    if side.lower() == "buy":
                        levels["take_profit"] = entry_price * (1 + tp_pct)
                    else:
                        levels["take_profit"] = entry_price * (1 - tp_pct)
                elif risk_rule.take_profit_absolute:
                    # Absolute value take profit
                    if side.lower() == "buy":
                        levels["take_profit"] = entry_price + float(risk_rule.take_profit_absolute)
                    else:
                        levels["take_profit"] = entry_price - float(risk_rule.take_profit_absolute)
            
            # Calculate Scaled Profit Targets
            if risk_rule.scaled_profit_enabled and risk_rule.scaled_profit_config:
                levels["scaled_targets"] = []
                for target in risk_rule.scaled_profit_config:
                    profit_pct = float(target["profit_target"]) / 100
                    if side.lower() == "buy":
                        target_price = entry_price * (1 + profit_pct)
                    else:
                        target_price = entry_price * (1 - profit_pct)
                    
                    levels["scaled_targets"].append({
                        "price": target_price,
                        "percentage": target["percentage"],
                        "profit_target": float(target["profit_target"])
                    })
            
            logger.info(f"Calculated position levels for {symbol}: {levels}")
            return levels
            
        except Exception as e:
            logger.error(f"Failed to calculate position levels: {e}")
            return {}
    
    async def setup_trailing_stop(self, position_id: int, symbol: str, 
                                entry_price: float, side: str, 
                                risk_rule: RiskManagementRule, db: Session):
        """Setup trailing stop for a position."""
        if not risk_rule.trailing_stop_enabled:
            return
        
        try:
            # Get initial ATR value if using ATR-based trailing
            atr_value = 0.0
            if risk_rule.trailing_stop_atr_multiplier:
                atr_value = await self._get_atr_value(symbol, risk_rule.atr_period or 14, db)
            
            # Calculate initial trailing distance
            if atr_value > 0 and risk_rule.trailing_stop_atr_multiplier:
                trailing_distance = atr_value * float(risk_rule.trailing_stop_atr_multiplier)
            else:
                trailing_distance = entry_price * (float(risk_rule.trailing_stop_percentage) / 100)
            
            # Initialize trailing stop
            if side.lower() == "buy":
                initial_stop = entry_price - trailing_distance
            else:
                initial_stop = entry_price + trailing_distance
            
            self.active_trailing_stops[f"{position_id}"] = {
                "symbol": symbol,
                "side": side,
                "entry_price": entry_price,
                "current_stop": initial_stop,
                "trailing_distance": trailing_distance,
                "highest_price": entry_price if side.lower() == "buy" else entry_price,
                "lowest_price": entry_price if side.lower() == "sell" else entry_price,
                "atr_based": atr_value > 0,
                "atr_period": risk_rule.atr_period or 14
            }
            
            logger.info(f"Setup trailing stop for position {position_id}: {initial_stop}")
            
        except Exception as e:
            logger.error(f"Failed to setup trailing stop: {e}")
    
    def _validate_scaled_profit_config(self, config: List[Dict]) -> bool:
        """Validate scaled profit taking configuration."""
        if not isinstance(config, list) or not config:
            raise ValueError("Scaled profit config must be a non-empty list")
        
        total_percentage = sum(target.get("percentage", 0) for target in config)
        if total_percentage != 100:
            raise ValueError(f"Scaled profit percentages must sum to 100, got {total_percentage}")
        
        for target in config:
            if not all(key in target for key in ["percentage", "profit_target"]):
                raise ValueError("Each scaled profit target must have 'percentage' and 'profit_target'")
            
            if target["percentage"] <= 0 or target["profit_target"] <= 0:
                raise ValueError("Percentage and profit target must be positive")
        
        return True
    
    async def _get_atr_value(self, symbol: str, period: int, db: Session) -> float:
        """Get ATR value for a symbol."""
        try:
            # Get recent market data
            market_data = db.query(MarketData).filter(
                MarketData.symbol == symbol
            ).order_by(MarketData.timestamp.desc()).limit(period + 5).all()
            
            if len(market_data) < period + 1:
                logger.warning(f"Insufficient market data for ATR calculation: {len(market_data)}")
                return 0.0
            
            # Extract price data (assuming we have OHLC data)
            # For now, using price as close, and estimating high/low
            close_prices = [float(md.price) for md in reversed(market_data)]
            high_prices = [price * 1.001 for price in close_prices]  # Estimate high
            low_prices = [price * 0.999 for price in close_prices]   # Estimate low
            
            atr = ATRCalculator.calculate_atr(high_prices, low_prices, close_prices, period)
            return atr
            
        except Exception as e:
            logger.error(f"Failed to calculate ATR for {symbol}: {e}")
            return 0.0


# Global risk management service instance
risk_management_service = RiskManagementService()
