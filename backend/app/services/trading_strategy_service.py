"""
Trading Strategy Service for autonomous trading and strategy management.
"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from decimal import Decimal
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc

from app.core.database import get_db
from app.db.models import (
    TradingStrategy, StrategyPerformance, RiskManagementRule,
    StrategyType, StrategyStatus, Order, Position, Trade, MarketData
)
from app.services.delta_exchange_service import DeltaExchangeService
from app.services.risk_management_service import risk_management_service
from app.services.env_auth_service import get_delta_credentials
import structlog

logger = structlog.get_logger(__name__)


class MarketConditionAnalyzer:
    """Analyzes market conditions to determine optimal trading strategies."""
    
    @staticmethod
    def calculate_volatility(prices: List[float], period: int = 20) -> float:
        """Calculate price volatility using standard deviation."""
        if len(prices) < period:
            return 0.0
        
        returns = [np.log(prices[i] / prices[i-1]) for i in range(1, len(prices))]
        return float(np.std(returns[-period:]) * np.sqrt(252))  # Annualized volatility
    
    @staticmethod
    def detect_trend(prices: List[float], short_period: int = 10, long_period: int = 20) -> str:
        """Detect market trend using moving averages."""
        if len(prices) < long_period:
            return "sideways"
        
        short_ma = np.mean(prices[-short_period:])
        long_ma = np.mean(prices[-long_period:])
        
        if short_ma > long_ma * 1.02:  # 2% threshold
            return "uptrend"
        elif short_ma < long_ma * 0.98:
            return "downtrend"
        else:
            return "sideways"
    
    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> float:
        """Calculate Relative Strength Index."""
        if len(prices) < period + 1:
            return 50.0
        
        deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        gains = [d if d > 0 else 0 for d in deltas]
        losses = [-d if d < 0 else 0 for d in deltas]
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return float(rsi)


class TradingStrategyService:
    """Service for managing and executing trading strategies."""
    
    def __init__(self):
        self.delta_service = None
        self.active_strategies: Dict[int, Dict] = {}
        self.market_analyzer = MarketConditionAnalyzer()
        
    async def initialize(self):
        """Initialize the trading strategy service."""
        credentials = get_delta_credentials()
        if credentials:
            self.delta_service = DeltaExchangeService(
                api_key=credentials["api_key"],
                api_secret=credentials["api_secret"]
            )
        await risk_management_service.initialize()
    
    def create_strategy(self, db: Session, strategy_data: Dict[str, Any]) -> TradingStrategy:
        """Create a new trading strategy."""
        try:
            strategy = TradingStrategy(**strategy_data)
            db.add(strategy)
            db.commit()
            db.refresh(strategy)
            
            logger.info(f"Created trading strategy: {strategy.name}")
            return strategy
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create strategy: {e}")
            raise
    
    def get_strategy_templates(self) -> Dict[str, Dict]:
        """Get predefined strategy templates."""
        return {
            "trend_following": {
                "name": "Trend Following Strategy",
                "description": "Follows market trends using moving averages and momentum",
                "strategy_type": StrategyType.TREND_FOLLOWING,
                "config": {
                    "short_ma_period": 10,
                    "long_ma_period": 20,
                    "momentum_threshold": 0.02,
                    "min_trend_strength": 0.015,
                    "entry_confirmation_bars": 2
                },
                "symbols": ["BTCUSDT", "ETHUSDT", "ADAUSDT"],
                "is_autonomous": True
            },
            "mean_reversion": {
                "name": "Mean Reversion Strategy",
                "description": "Trades against extreme price movements expecting reversion",
                "strategy_type": StrategyType.MEAN_REVERSION,
                "config": {
                    "rsi_period": 14,
                    "rsi_oversold": 30,
                    "rsi_overbought": 70,
                    "bollinger_period": 20,
                    "bollinger_std": 2.0,
                    "mean_reversion_threshold": 0.05
                },
                "symbols": ["BTCUSDT", "ETHUSDT"],
                "is_autonomous": True
            },
            "momentum": {
                "name": "Momentum Strategy",
                "description": "Captures strong price movements with momentum indicators",
                "strategy_type": StrategyType.MOMENTUM,
                "config": {
                    "momentum_period": 12,
                    "momentum_threshold": 0.03,
                    "volume_confirmation": True,
                    "breakout_confirmation": True,
                    "min_volume_ratio": 1.5
                },
                "symbols": ["BTCUSDT", "ETHUSDT", "BNBUSDT"],
                "is_autonomous": True
            },
            "scalping": {
                "name": "Scalping Strategy",
                "description": "High-frequency trading for small, quick profits",
                "strategy_type": StrategyType.SCALPING,
                "config": {
                    "tick_size": 0.01,
                    "spread_threshold": 0.001,
                    "hold_time_max": 300,  # 5 minutes
                    "profit_target": 0.002,  # 0.2%
                    "max_trades_per_hour": 20
                },
                "symbols": ["BTCUSDT"],
                "is_autonomous": True
            }
        }
    
    async def analyze_market_conditions(self, symbol: str, db: Session) -> Dict[str, Any]:
        """Analyze current market conditions for a symbol."""
        try:
            # Get recent market data
            market_data = db.query(MarketData).filter(
                MarketData.symbol == symbol
            ).order_by(MarketData.timestamp.desc()).limit(100).all()
            
            if len(market_data) < 20:
                return {"error": "Insufficient market data"}
            
            prices = [float(md.price) for md in reversed(market_data)]
            
            # Calculate market indicators
            volatility = self.market_analyzer.calculate_volatility(prices)
            trend = self.market_analyzer.detect_trend(prices)
            rsi = self.market_analyzer.calculate_rsi(prices)
            
            # Determine market regime
            if volatility > 0.4:
                regime = "high_volatility"
            elif volatility < 0.15:
                regime = "low_volatility"
            else:
                regime = "normal_volatility"
            
            # Recommend strategies based on conditions
            recommended_strategies = self._recommend_strategies(trend, volatility, rsi)
            
            return {
                "symbol": symbol,
                "volatility": volatility,
                "trend": trend,
                "rsi": rsi,
                "regime": regime,
                "recommended_strategies": recommended_strategies,
                "timestamp": datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Failed to analyze market conditions for {symbol}: {e}")
            return {"error": str(e)}
    
    def _recommend_strategies(self, trend: str, volatility: float, rsi: float) -> List[str]:
        """Recommend strategies based on market conditions."""
        recommendations = []
        
        # Trend-based recommendations
        if trend in ["uptrend", "downtrend"]:
            recommendations.append("trend_following")
            if volatility > 0.3:
                recommendations.append("momentum")
        
        # Mean reversion for sideways markets
        if trend == "sideways" and volatility < 0.25:
            recommendations.append("mean_reversion")
        
        # RSI-based recommendations
        if rsi > 70 or rsi < 30:
            recommendations.append("mean_reversion")
        
        # High volatility recommendations
        if volatility > 0.4:
            recommendations.append("momentum")
        elif volatility < 0.15:
            recommendations.append("scalping")
        
        return list(set(recommendations))  # Remove duplicates
    
    async def execute_strategy_signal(self, strategy: TradingStrategy, signal: Dict[str, Any], 
                                    db: Session) -> Optional[Dict[str, Any]]:
        """Execute a trading signal from a strategy."""
        try:
            if not self.delta_service:
                logger.error("Delta Exchange service not initialized")
                return None
            
            symbol = signal["symbol"]
            side = signal["side"]
            quantity = signal["quantity"]
            order_type = signal.get("order_type", "market")
            price = signal.get("price")
            
            # Apply risk management
            if strategy.risk_rule:
                # Check position size limits
                if quantity > float(strategy.risk_rule.max_position_size):
                    logger.warning(f"Order quantity {quantity} exceeds max position size")
                    quantity = float(strategy.risk_rule.max_position_size)
                
                # Check daily loss limits
                daily_pnl = self._get_daily_pnl(strategy.id, db)
                if daily_pnl < -float(strategy.risk_rule.max_daily_loss):
                    logger.warning(f"Daily loss limit reached for strategy {strategy.name}")
                    return None
            
            # Place order through Delta Exchange
            order_result = await self.delta_service.place_order(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price
            )
            
            if order_result.get("success"):
                # Record the trade
                trade_data = {
                    "strategy_id": strategy.id,
                    "symbol": symbol,
                    "side": side,
                    "quantity": quantity,
                    "price": price or order_result.get("executed_price", 0),
                    "delta_order_id": order_result.get("order_id")
                }
                
                # Setup risk management for the position
                if strategy.risk_rule and side.lower() == "buy":
                    entry_price = price or order_result.get("executed_price", 0)
                    levels = await risk_management_service.calculate_position_levels(
                        symbol, entry_price, side, strategy.risk_rule, db
                    )
                    
                    # Setup trailing stop if enabled
                    if strategy.risk_rule.trailing_stop_enabled:
                        await risk_management_service.setup_trailing_stop(
                            order_result.get("order_id"), symbol, entry_price, 
                            side, strategy.risk_rule, db
                        )
                
                logger.info(f"Executed strategy signal: {signal}")
                return {
                    "success": True,
                    "order_id": order_result.get("order_id"),
                    "trade_data": trade_data
                }
            else:
                logger.error(f"Failed to execute order: {order_result}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to execute strategy signal: {e}")
            return None
    
    def _get_daily_pnl(self, strategy_id: int, db: Session) -> float:
        """Get daily P&L for a strategy."""
        try:
            today = datetime.now().date()
            performance = db.query(StrategyPerformance).filter(
                and_(
                    StrategyPerformance.strategy_id == strategy_id,
                    StrategyPerformance.date >= today
                )
            ).first()
            
            return float(performance.daily_pnl) if performance else 0.0
            
        except Exception as e:
            logger.error(f"Failed to get daily P&L: {e}")
            return 0.0
    
    async def update_strategy_performance(self, strategy_id: int, db: Session):
        """Update performance metrics for a strategy."""
        try:
            strategy = db.query(TradingStrategy).filter(
                TradingStrategy.id == strategy_id
            ).first()
            
            if not strategy:
                return
            
            # Get today's trades
            today = datetime.now().date()
            today_trades = db.query(Trade).filter(
                and_(
                    Trade.strategy_id == strategy_id,
                    Trade.timestamp >= today
                )
            ).all()
            
            if not today_trades:
                return
            
            # Calculate performance metrics
            total_pnl = sum(float(trade.quantity) * float(trade.price) * 
                          (1 if trade.side.value == "sell" else -1) for trade in today_trades)
            
            winning_trades = len([t for t in today_trades if self._is_winning_trade(t)])
            losing_trades = len(today_trades) - winning_trades
            win_rate = (winning_trades / len(today_trades)) * 100 if today_trades else 0
            
            # Update or create performance record
            performance = db.query(StrategyPerformance).filter(
                and_(
                    StrategyPerformance.strategy_id == strategy_id,
                    StrategyPerformance.date >= today
                )
            ).first()
            
            if not performance:
                performance = StrategyPerformance(
                    strategy_id=strategy_id,
                    date=datetime.now()
                )
                db.add(performance)
            
            performance.trades_count = len(today_trades)
            performance.winning_trades = winning_trades
            performance.losing_trades = losing_trades
            performance.daily_pnl = Decimal(str(total_pnl))
            performance.win_rate = Decimal(str(win_rate))
            
            db.commit()
            
            # Update strategy totals
            strategy.total_trades += len(today_trades)
            strategy.winning_trades += winning_trades
            strategy.losing_trades += losing_trades
            strategy.total_pnl += Decimal(str(total_pnl))
            
            db.commit()
            
            logger.info(f"Updated performance for strategy {strategy.name}")
            
        except Exception as e:
            logger.error(f"Failed to update strategy performance: {e}")
            db.rollback()
    
    def _is_winning_trade(self, trade: Trade) -> bool:
        """Determine if a trade is winning (simplified logic)."""
        # This is a simplified implementation
        # In reality, you'd need to track entry/exit prices and calculate actual P&L
        return True  # Placeholder


# Global trading strategy service instance
trading_strategy_service = TradingStrategyService()
