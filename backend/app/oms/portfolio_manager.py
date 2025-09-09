"""
Advanced Portfolio Manager - Sophisticated portfolio management and optimization.
Handles multi-asset portfolios, risk management, and rebalancing.
"""

import time
import math
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)

class PositionType(Enum):
    LONG = "long"
    SHORT = "short"

class RebalanceStrategy(Enum):
    THRESHOLD = "threshold"
    PERIODIC = "periodic"
    VOLATILITY_TARGET = "volatility_target"
    RISK_PARITY = "risk_parity"
    MEAN_REVERSION = "mean_reversion"

class RiskMetric(Enum):
    VAR = "var"  # Value at Risk
    CVAR = "cvar"  # Conditional Value at Risk
    VOLATILITY = "volatility"
    SHARPE_RATIO = "sharpe_ratio"
    MAX_DRAWDOWN = "max_drawdown"
    BETA = "beta"

@dataclass
class Position:
    """Individual position in portfolio."""
    symbol: str
    quantity: float
    average_price: float
    current_price: float
    position_type: PositionType
    market_value: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    weight: float = 0.0
    last_updated: float = field(default_factory=time.time)
    
    def __post_init__(self):
        self.market_value = self.quantity * self.current_price
        if self.position_type == PositionType.LONG:
            self.unrealized_pnl = (self.current_price - self.average_price) * self.quantity
        else:
            self.unrealized_pnl = (self.average_price - self.current_price) * self.quantity

@dataclass
class PortfolioMetrics:
    """Portfolio performance metrics."""
    total_value: float
    total_pnl: float
    total_return: float
    volatility: float
    sharpe_ratio: float
    max_drawdown: float
    var_95: float
    cvar_95: float
    beta: float
    alpha: float
    information_ratio: float
    calmar_ratio: float
    sortino_ratio: float
    calculated_at: float = field(default_factory=time.time)

@dataclass
class RiskLimits:
    """Portfolio risk limits."""
    max_position_weight: float = 0.2  # 20% max per position
    max_sector_weight: float = 0.4    # 40% max per sector
    max_leverage: float = 2.0         # 2x max leverage
    max_var_95: float = 0.05          # 5% daily VaR
    max_drawdown: float = 0.15        # 15% max drawdown
    min_liquidity_days: float = 5.0   # 5 days to liquidate
    correlation_limit: float = 0.8    # Max correlation between positions

@dataclass
class RebalanceSignal:
    """Rebalancing signal."""
    symbol: str
    current_weight: float
    target_weight: float
    weight_diff: float
    trade_quantity: float
    trade_value: float
    urgency: float  # 0-1
    reason: str

class AdvancedPortfolioManager:
    """
    Advanced portfolio manager with sophisticated risk management and optimization.
    """
    
    def __init__(self, portfolio_id: str, initial_capital: float = 1000000.0):
        self.portfolio_id = portfolio_id
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        
        # Portfolio state
        self.positions: Dict[str, Position] = {}
        self.cash_balance = initial_capital
        self.target_weights: Dict[str, float] = {}
        self.risk_limits = RiskLimits()
        
        # Performance tracking
        self.historical_values: List[Tuple[float, float]] = []  # (timestamp, value)
        self.historical_returns: List[float] = []
        self.benchmark_returns: List[float] = []
        
        # Risk management
        self.correlation_matrix: Dict[Tuple[str, str], float] = {}
        self.volatility_estimates: Dict[str, float] = {}
        self.beta_estimates: Dict[str, float] = {}
        
        # Rebalancing
        self.last_rebalance: float = time.time()
        self.rebalance_threshold = 0.05  # 5% weight deviation
        self.rebalance_frequency = 86400  # Daily
        
    async def add_position(
        self, 
        symbol: str, 
        quantity: float, 
        price: float, 
        position_type: PositionType = PositionType.LONG
    ) -> Dict[str, Any]:
        """Add or update position in portfolio."""
        
        try:
            trade_value = quantity * price
            
            # Check if we have enough cash for long positions
            if position_type == PositionType.LONG and trade_value > self.cash_balance:
                raise ValueError(f"Insufficient cash: need {trade_value}, have {self.cash_balance}")
            
            # Update or create position
            if symbol in self.positions:
                existing_pos = self.positions[symbol]
                
                # Calculate new average price
                total_quantity = existing_pos.quantity + quantity
                if total_quantity != 0:
                    new_avg_price = (
                        (existing_pos.quantity * existing_pos.average_price) + 
                        (quantity * price)
                    ) / total_quantity
                else:
                    new_avg_price = price
                
                # Update position
                existing_pos.quantity = total_quantity
                existing_pos.average_price = new_avg_price
                existing_pos.current_price = price
                existing_pos.last_updated = time.time()
                
            else:
                # Create new position
                self.positions[symbol] = Position(
                    symbol=symbol,
                    quantity=quantity,
                    average_price=price,
                    current_price=price,
                    position_type=position_type
                )
            
            # Update cash balance
            if position_type == PositionType.LONG:
                self.cash_balance -= trade_value
            else:
                self.cash_balance += trade_value  # Short sale proceeds
            
            # Update portfolio metrics
            await self._update_portfolio_metrics()
            
            # Check risk limits
            risk_violations = await self._check_risk_limits()
            
            logger.info(f"Added position: {quantity} {symbol} at {price}")
            
            return {
                "status": "success",
                "position": self.positions[symbol],
                "cash_balance": self.cash_balance,
                "risk_violations": risk_violations
            }
            
        except Exception as e:
            logger.error(f"Error adding position: {e}")
            raise
    
    async def update_prices(self, price_updates: Dict[str, float]) -> Dict[str, Any]:
        """Update current prices for all positions."""
        
        updated_positions = []
        
        for symbol, new_price in price_updates.items():
            if symbol in self.positions:
                position = self.positions[symbol]
                old_price = position.current_price
                position.current_price = new_price
                position.last_updated = time.time()
                
                # Recalculate metrics
                position.market_value = position.quantity * new_price
                if position.position_type == PositionType.LONG:
                    position.unrealized_pnl = (new_price - position.average_price) * position.quantity
                else:
                    position.unrealized_pnl = (position.average_price - new_price) * position.quantity
                
                updated_positions.append({
                    "symbol": symbol,
                    "old_price": old_price,
                    "new_price": new_price,
                    "pnl_change": (new_price - old_price) * position.quantity
                })
        
        # Update portfolio metrics
        await self._update_portfolio_metrics()
        
        # Check for rebalancing signals
        rebalance_signals = await self._check_rebalancing_signals()
        
        return {
            "updated_positions": updated_positions,
            "portfolio_value": self.get_portfolio_value(),
            "rebalance_signals": rebalance_signals
        }
    
    def get_portfolio_value(self) -> float:
        """Calculate total portfolio value."""
        positions_value = sum(pos.market_value for pos in self.positions.values())
        return self.cash_balance + positions_value
    
    async def calculate_portfolio_metrics(self) -> PortfolioMetrics:
        """Calculate comprehensive portfolio metrics."""
        
        if not self.historical_returns:
            # Initialize with zero metrics
            return PortfolioMetrics(
                total_value=self.get_portfolio_value(),
                total_pnl=0.0,
                total_return=0.0,
                volatility=0.0,
                sharpe_ratio=0.0,
                max_drawdown=0.0,
                var_95=0.0,
                cvar_95=0.0,
                beta=0.0,
                alpha=0.0,
                information_ratio=0.0,
                calmar_ratio=0.0,
                sortino_ratio=0.0
            )
        
        returns = np.array(self.historical_returns)
        
        # Basic metrics
        total_value = self.get_portfolio_value()
        total_pnl = total_value - self.initial_capital
        total_return = total_pnl / self.initial_capital
        
        # Risk metrics
        volatility = np.std(returns) * np.sqrt(252)  # Annualized
        mean_return = np.mean(returns)
        
        # Sharpe ratio (assuming 2% risk-free rate)
        risk_free_rate = 0.02 / 252  # Daily
        excess_returns = returns - risk_free_rate
        sharpe_ratio = np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252) if np.std(excess_returns) > 0 else 0
        
        # Maximum drawdown
        cumulative_returns = np.cumprod(1 + returns)
        running_max = np.maximum.accumulate(cumulative_returns)
        drawdowns = (cumulative_returns - running_max) / running_max
        max_drawdown = np.min(drawdowns)
        
        # VaR and CVaR (95% confidence)
        var_95 = np.percentile(returns, 5)
        cvar_95 = np.mean(returns[returns <= var_95])
        
        # Beta (if benchmark returns available)
        beta = 0.0
        alpha = 0.0
        if self.benchmark_returns and len(self.benchmark_returns) == len(returns):
            benchmark_returns = np.array(self.benchmark_returns)
            covariance = np.cov(returns, benchmark_returns)[0, 1]
            benchmark_variance = np.var(benchmark_returns)
            beta = covariance / benchmark_variance if benchmark_variance > 0 else 0
            alpha = mean_return - beta * np.mean(benchmark_returns)
        
        # Information ratio
        if self.benchmark_returns and len(self.benchmark_returns) == len(returns):
            active_returns = returns - np.array(self.benchmark_returns)
            information_ratio = np.mean(active_returns) / np.std(active_returns) if np.std(active_returns) > 0 else 0
        else:
            information_ratio = 0.0
        
        # Calmar ratio
        calmar_ratio = (mean_return * 252) / abs(max_drawdown) if max_drawdown < 0 else 0
        
        # Sortino ratio
        downside_returns = returns[returns < 0]
        downside_deviation = np.std(downside_returns) if len(downside_returns) > 0 else 0
        sortino_ratio = np.mean(excess_returns) / downside_deviation * np.sqrt(252) if downside_deviation > 0 else 0
        
        return PortfolioMetrics(
            total_value=total_value,
            total_pnl=total_pnl,
            total_return=total_return,
            volatility=volatility,
            sharpe_ratio=sharpe_ratio,
            max_drawdown=max_drawdown,
            var_95=var_95,
            cvar_95=cvar_95,
            beta=beta,
            alpha=alpha,
            information_ratio=information_ratio,
            calmar_ratio=calmar_ratio,
            sortino_ratio=sortino_ratio
        )
    
    async def _update_portfolio_metrics(self):
        """Update portfolio metrics and history."""
        
        current_value = self.get_portfolio_value()
        current_time = time.time()
        
        # Add to historical values
        self.historical_values.append((current_time, current_value))
        
        # Calculate return if we have previous value
        if len(self.historical_values) > 1:
            prev_value = self.historical_values[-2][1]
            if prev_value > 0:
                return_pct = (current_value - prev_value) / prev_value
                self.historical_returns.append(return_pct)
        
        # Keep only recent history (1 year)
        cutoff_time = current_time - 365 * 24 * 3600
        self.historical_values = [
            (t, v) for t, v in self.historical_values if t > cutoff_time
        ]
        
        # Update position weights
        total_value = current_value
        for position in self.positions.values():
            position.weight = position.market_value / total_value if total_value > 0 else 0
    
    async def _check_risk_limits(self) -> List[Dict[str, Any]]:
        """Check portfolio against risk limits."""
        
        violations = []
        total_value = self.get_portfolio_value()
        
        # Position weight limits
        for symbol, position in self.positions.items():
            weight = position.weight
            if weight > self.risk_limits.max_position_weight:
                violations.append({
                    "type": "position_weight",
                    "symbol": symbol,
                    "current": weight,
                    "limit": self.risk_limits.max_position_weight,
                    "severity": "high"
                })
        
        # Leverage limit
        gross_exposure = sum(abs(pos.market_value) for pos in self.positions.values())
        leverage = gross_exposure / total_value if total_value > 0 else 0
        if leverage > self.risk_limits.max_leverage:
            violations.append({
                "type": "leverage",
                "current": leverage,
                "limit": self.risk_limits.max_leverage,
                "severity": "high"
            })
        
        # VaR limit (if we have enough history)
        if len(self.historical_returns) > 30:
            var_95 = np.percentile(self.historical_returns, 5)
            if abs(var_95) > self.risk_limits.max_var_95:
                violations.append({
                    "type": "var_95",
                    "current": abs(var_95),
                    "limit": self.risk_limits.max_var_95,
                    "severity": "medium"
                })
        
        return violations
    
    async def _check_rebalancing_signals(self) -> List[RebalanceSignal]:
        """Check if portfolio needs rebalancing."""
        
        signals = []
        total_value = self.get_portfolio_value()
        
        if not self.target_weights:
            return signals
        
        for symbol, target_weight in self.target_weights.items():
            current_weight = 0.0
            if symbol in self.positions:
                current_weight = self.positions[symbol].weight
            
            weight_diff = target_weight - current_weight
            
            # Check if deviation exceeds threshold
            if abs(weight_diff) > self.rebalance_threshold:
                trade_value = weight_diff * total_value
                
                # Estimate trade quantity (simplified)
                if symbol in self.positions:
                    current_price = self.positions[symbol].current_price
                else:
                    current_price = 50000.0  # Default price for new positions
                
                trade_quantity = trade_value / current_price
                
                # Calculate urgency based on deviation size
                urgency = min(1.0, abs(weight_diff) / (2 * self.rebalance_threshold))
                
                signal = RebalanceSignal(
                    symbol=symbol,
                    current_weight=current_weight,
                    target_weight=target_weight,
                    weight_diff=weight_diff,
                    trade_quantity=trade_quantity,
                    trade_value=trade_value,
                    urgency=urgency,
                    reason=f"Weight deviation: {weight_diff:.3f}"
                )
                signals.append(signal)
        
        return signals
    
    def set_target_weights(self, target_weights: Dict[str, float]):
        """Set target portfolio weights."""
        
        # Validate weights sum to 1.0
        total_weight = sum(target_weights.values())
        if abs(total_weight - 1.0) > 0.01:
            raise ValueError(f"Target weights must sum to 1.0, got {total_weight}")
        
        self.target_weights = target_weights.copy()
        logger.info(f"Updated target weights: {target_weights}")
    
    async def execute_rebalancing(self, signals: List[RebalanceSignal]) -> Dict[str, Any]:
        """Execute rebalancing trades."""
        
        executed_trades = []
        failed_trades = []
        
        for signal in signals:
            try:
                # Determine trade direction
                if signal.trade_quantity > 0:
                    # Buy more
                    position_type = PositionType.LONG
                    quantity = abs(signal.trade_quantity)
                else:
                    # Sell/reduce position
                    if signal.symbol in self.positions:
                        # Reduce existing position
                        existing_qty = self.positions[signal.symbol].quantity
                        quantity = min(abs(signal.trade_quantity), existing_qty)
                        
                        # Update position
                        self.positions[signal.symbol].quantity -= quantity
                        if self.positions[signal.symbol].quantity <= 0:
                            del self.positions[signal.symbol]
                        
                        # Update cash
                        current_price = self.positions[signal.symbol].current_price if signal.symbol in self.positions else 50000.0
                        self.cash_balance += quantity * current_price
                        
                        executed_trades.append({
                            "symbol": signal.symbol,
                            "action": "sell",
                            "quantity": quantity,
                            "price": current_price
                        })
                        continue
                
                # For buy orders, add position
                if signal.trade_quantity > 0:
                    current_price = 50000.0  # Simplified price
                    await self.add_position(signal.symbol, quantity, current_price, position_type)
                    
                    executed_trades.append({
                        "symbol": signal.symbol,
                        "action": "buy",
                        "quantity": quantity,
                        "price": current_price
                    })
                
            except Exception as e:
                failed_trades.append({
                    "symbol": signal.symbol,
                    "error": str(e)
                })
                logger.error(f"Failed to execute rebalancing trade for {signal.symbol}: {e}")
        
        self.last_rebalance = time.time()
        
        return {
            "executed_trades": executed_trades,
            "failed_trades": failed_trades,
            "rebalance_timestamp": self.last_rebalance
        }
    
    def get_portfolio_summary(self) -> Dict[str, Any]:
        """Get comprehensive portfolio summary."""
        
        total_value = self.get_portfolio_value()
        total_pnl = sum(pos.unrealized_pnl for pos in self.positions.values())
        
        position_summary = []
        for symbol, position in self.positions.items():
            position_summary.append({
                "symbol": symbol,
                "quantity": position.quantity,
                "average_price": position.average_price,
                "current_price": position.current_price,
                "market_value": position.market_value,
                "unrealized_pnl": position.unrealized_pnl,
                "weight": position.weight,
                "position_type": position.position_type.value
            })
        
        return {
            "portfolio_id": self.portfolio_id,
            "total_value": total_value,
            "cash_balance": self.cash_balance,
            "total_pnl": total_pnl,
            "total_return": total_pnl / self.initial_capital,
            "position_count": len(self.positions),
            "positions": position_summary,
            "target_weights": self.target_weights,
            "last_rebalance": self.last_rebalance,
            "risk_limits": {
                "max_position_weight": self.risk_limits.max_position_weight,
                "max_leverage": self.risk_limits.max_leverage,
                "max_var_95": self.risk_limits.max_var_95
            }
        }

# Global portfolio manager instances
portfolio_managers: Dict[str, AdvancedPortfolioManager] = {}

def get_portfolio_manager(portfolio_id: str, initial_capital: float = 1000000.0) -> AdvancedPortfolioManager:
    """Get or create portfolio manager instance."""
    if portfolio_id not in portfolio_managers:
        portfolio_managers[portfolio_id] = AdvancedPortfolioManager(portfolio_id, initial_capital)
    return portfolio_managers[portfolio_id]
