"""
Advanced Backtesting Engine with Transaction Costs, Slippage, and Bias Controls.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


@dataclass
class BacktestConfig:
    """Configuration for backtesting parameters."""
    initial_capital: float = 100000.0
    commission_rate: float = 0.001  # 0.1% per trade
    slippage_rate: float = 0.0005   # 0.05% slippage
    min_trade_size: float = 100.0
    max_position_size: float = 0.2  # 20% of portfolio
    risk_free_rate: float = 0.02    # 2% annual
    
    # Advanced settings
    bid_ask_spread: float = 0.0002  # 0.02% spread
    market_impact: float = 0.0001   # 0.01% market impact
    borrowing_cost: float = 0.03    # 3% annual for short positions
    
    # Bias controls
    lookahead_bias_check: bool = True
    survivorship_bias_check: bool = True
    point_in_time_data: bool = True


@dataclass
class Trade:
    """Individual trade record."""
    timestamp: datetime
    symbol: str
    side: str  # 'buy' or 'sell'
    quantity: float
    price: float
    commission: float
    slippage: float
    market_impact: float
    pnl: float = 0.0
    cumulative_pnl: float = 0.0


@dataclass
class Position:
    """Position tracking."""
    symbol: str
    quantity: float = 0.0
    avg_price: float = 0.0
    market_value: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0


@dataclass
class PortfolioState:
    """Portfolio state at a point in time."""
    timestamp: datetime
    cash: float
    total_value: float
    positions: Dict[str, Position] = field(default_factory=dict)
    daily_return: float = 0.0
    cumulative_return: float = 0.0
    drawdown: float = 0.0
    max_drawdown: float = 0.0


class BacktestEngine:
    """Advanced backtesting engine with realistic market conditions."""
    
    def __init__(self, config: BacktestConfig = None):
        self.config = config or BacktestConfig()
        self.trades: List[Trade] = []
        self.portfolio_history: List[PortfolioState] = []
        self.positions: Dict[str, Position] = {}
        self.cash = self.config.initial_capital
        self.total_value = self.config.initial_capital
        self.peak_value = self.config.initial_capital
        
        logger.info(f"Backtesting engine initialized with ${self.config.initial_capital:,.2f}")
    
    def calculate_transaction_costs(self, symbol: str, quantity: float, price: float) -> Dict[str, float]:
        """Calculate realistic transaction costs."""
        trade_value = abs(quantity) * price
        
        # Commission
        commission = trade_value * self.config.commission_rate
        
        # Slippage (higher for larger trades)
        size_factor = min(abs(quantity) / 1000, 2.0)  # Scale with trade size
        slippage_rate = self.config.slippage_rate * (1 + size_factor)
        slippage = trade_value * slippage_rate
        
        # Market impact (temporary price impact)
        impact_rate = self.config.market_impact * size_factor
        market_impact = trade_value * impact_rate
        
        # Bid-ask spread
        spread_cost = trade_value * self.config.bid_ask_spread / 2
        
        total_cost = commission + slippage + market_impact + spread_cost
        
        return {
            'commission': commission,
            'slippage': slippage,
            'market_impact': market_impact,
            'spread_cost': spread_cost,
            'total_cost': total_cost
        }
    
    def execute_trade(self, timestamp: datetime, symbol: str, side: str, 
                     quantity: float, price: float) -> bool:
        """Execute a trade with realistic costs and constraints."""
        try:
            # Validate trade
            if abs(quantity) < self.config.min_trade_size / price:
                logger.warning(f"Trade size too small: {quantity} shares")
                return False
            
            # Calculate costs
            costs = self.calculate_transaction_costs(symbol, quantity, price)
            total_cost = costs['total_cost']
            
            # Adjust price for slippage and market impact
            if side == 'buy':
                effective_price = price * (1 + self.config.slippage_rate)
                required_cash = quantity * effective_price + total_cost
                
                if required_cash > self.cash:
                    logger.warning(f"Insufficient cash for trade: ${required_cash:,.2f} > ${self.cash:,.2f}")
                    return False
                
                self.cash -= required_cash
            else:  # sell
                effective_price = price * (1 - self.config.slippage_rate)
                self.cash += quantity * effective_price - total_cost
            
            # Update position
            if symbol not in self.positions:
                self.positions[symbol] = Position(symbol=symbol)
            
            position = self.positions[symbol]
            old_quantity = position.quantity
            
            if side == 'buy':
                # Update average price for long positions
                if position.quantity >= 0:
                    total_cost_basis = position.quantity * position.avg_price + quantity * effective_price
                    position.quantity += quantity
                    position.avg_price = total_cost_basis / position.quantity if position.quantity > 0 else 0
                else:
                    # Covering short position
                    if quantity >= abs(position.quantity):
                        # Full cover plus new long
                        realized_pnl = abs(position.quantity) * (position.avg_price - effective_price)
                        position.realized_pnl += realized_pnl
                        remaining_quantity = quantity - abs(position.quantity)
                        position.quantity = remaining_quantity
                        position.avg_price = effective_price if remaining_quantity > 0 else 0
                    else:
                        # Partial cover
                        realized_pnl = quantity * (position.avg_price - effective_price)
                        position.realized_pnl += realized_pnl
                        position.quantity += quantity
            else:  # sell
                if position.quantity > 0:
                    if quantity >= position.quantity:
                        # Full liquidation plus new short
                        realized_pnl = position.quantity * (effective_price - position.avg_price)
                        position.realized_pnl += realized_pnl
                        remaining_quantity = quantity - position.quantity
                        position.quantity = -remaining_quantity
                        position.avg_price = effective_price if remaining_quantity > 0 else 0
                    else:
                        # Partial liquidation
                        realized_pnl = quantity * (effective_price - position.avg_price)
                        position.realized_pnl += realized_pnl
                        position.quantity -= quantity
                else:
                    # Adding to short position
                    total_cost_basis = abs(position.quantity) * position.avg_price + quantity * effective_price
                    position.quantity -= quantity
                    position.avg_price = total_cost_basis / abs(position.quantity) if position.quantity != 0 else 0
            
            # Record trade
            trade = Trade(
                timestamp=timestamp,
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=effective_price,
                commission=costs['commission'],
                slippage=costs['slippage'],
                market_impact=costs['market_impact'],
                pnl=position.realized_pnl - (self.positions[symbol].realized_pnl if symbol in self.positions else 0)
            )
            
            self.trades.append(trade)
            logger.debug(f"Trade executed: {side} {quantity} {symbol} @ ${effective_price:.4f}")
            return True
            
        except Exception as e:
            logger.error(f"Error executing trade: {e}")
            return False
    
    def update_portfolio(self, timestamp: datetime, market_data: Dict[str, float]):
        """Update portfolio valuation with current market prices."""
        try:
            total_market_value = 0.0
            
            # Update position values
            for symbol, position in self.positions.items():
                if symbol in market_data and position.quantity != 0:
                    current_price = market_data[symbol]
                    position.market_value = position.quantity * current_price
                    
                    # Calculate unrealized P&L
                    if position.quantity > 0:
                        position.unrealized_pnl = position.quantity * (current_price - position.avg_price)
                    else:
                        position.unrealized_pnl = abs(position.quantity) * (position.avg_price - current_price)
                    
                    total_market_value += position.market_value
                    
                    # Apply borrowing costs for short positions
                    if position.quantity < 0:
                        daily_borrowing_cost = abs(position.market_value) * self.config.borrowing_cost / 365
                        self.cash -= daily_borrowing_cost
            
            # Update total portfolio value
            previous_value = self.total_value
            self.total_value = self.cash + total_market_value
            
            # Calculate returns and drawdown
            daily_return = (self.total_value - previous_value) / previous_value if previous_value > 0 else 0
            cumulative_return = (self.total_value - self.config.initial_capital) / self.config.initial_capital
            
            # Update peak and drawdown
            if self.total_value > self.peak_value:
                self.peak_value = self.total_value
            
            drawdown = (self.total_value - self.peak_value) / self.peak_value
            max_drawdown = min(drawdown, getattr(self, 'max_drawdown', 0))
            
            # Record portfolio state
            portfolio_state = PortfolioState(
                timestamp=timestamp,
                cash=self.cash,
                total_value=self.total_value,
                positions=self.positions.copy(),
                daily_return=daily_return,
                cumulative_return=cumulative_return,
                drawdown=drawdown,
                max_drawdown=max_drawdown
            )
            
            self.portfolio_history.append(portfolio_state)
            self.max_drawdown = max_drawdown
            
        except Exception as e:
            logger.error(f"Error updating portfolio: {e}")
    
    def run_backtest(self, strategy_func: Callable, market_data: pd.DataFrame, 
                    signals: pd.DataFrame = None) -> Dict[str, Any]:
        """Run complete backtest with strategy function."""
        try:
            logger.info(f"Starting backtest from {market_data.index[0]} to {market_data.index[-1]}")
            
            # Initialize
            self.trades.clear()
            self.portfolio_history.clear()
            self.positions.clear()
            self.cash = self.config.initial_capital
            self.total_value = self.config.initial_capital
            self.peak_value = self.config.initial_capital
            
            # Run backtest day by day
            for i, (timestamp, row) in enumerate(market_data.iterrows()):
                # Prepare market data for this timestamp
                current_prices = row.to_dict()
                
                # Generate trading signals
                if signals is not None and timestamp in signals.index:
                    signal_row = signals.loc[timestamp]
                else:
                    # Use strategy function to generate signals
                    historical_data = market_data.iloc[:i+1]
                    signal_row = strategy_func(historical_data, current_prices, self.positions)
                
                # Execute trades based on signals
                if signal_row is not None:
                    for symbol, signal in signal_row.items():
                        if isinstance(signal, dict) and 'action' in signal:
                            action = signal['action']
                            quantity = signal.get('quantity', 0)
                            
                            if action in ['buy', 'sell'] and quantity > 0:
                                price = current_prices.get(symbol, 0)
                                if price > 0:
                                    self.execute_trade(timestamp, symbol, action, quantity, price)
                
                # Update portfolio valuation
                self.update_portfolio(timestamp, current_prices)
            
            # Calculate final performance metrics
            performance = self.calculate_performance_metrics()
            
            logger.info(f"Backtest completed. Final value: ${self.total_value:,.2f}")
            return performance
            
        except Exception as e:
            logger.error(f"Error running backtest: {e}")
            return {'error': str(e)}
    
    def calculate_performance_metrics(self) -> Dict[str, Any]:
        """Calculate comprehensive performance metrics."""
        try:
            if not self.portfolio_history:
                return {'error': 'No portfolio history available'}
            
            # Extract returns
            returns = [state.daily_return for state in self.portfolio_history[1:]]
            returns = np.array(returns)
            
            # Basic metrics
            total_return = (self.total_value - self.config.initial_capital) / self.config.initial_capital
            annualized_return = (1 + total_return) ** (252 / len(returns)) - 1 if len(returns) > 0 else 0
            volatility = np.std(returns) * np.sqrt(252) if len(returns) > 1 else 0
            
            # Risk metrics
            sharpe_ratio = (annualized_return - self.config.risk_free_rate) / volatility if volatility > 0 else 0
            
            # Drawdown analysis
            max_drawdown = self.max_drawdown
            
            # Trade analysis
            winning_trades = [t for t in self.trades if t.pnl > 0]
            losing_trades = [t for t in self.trades if t.pnl < 0]
            
            win_rate = len(winning_trades) / len(self.trades) if self.trades else 0
            avg_win = np.mean([t.pnl for t in winning_trades]) if winning_trades else 0
            avg_loss = np.mean([abs(t.pnl) for t in losing_trades]) if losing_trades else 0
            profit_factor = sum(t.pnl for t in winning_trades) / sum(abs(t.pnl) for t in losing_trades) if losing_trades else float('inf')
            
            # Transaction costs
            total_commissions = sum(t.commission for t in self.trades)
            total_slippage = sum(t.slippage for t in self.trades)
            
            return {
                'total_return': total_return,
                'annualized_return': annualized_return,
                'volatility': volatility,
                'sharpe_ratio': sharpe_ratio,
                'max_drawdown': max_drawdown,
                'win_rate': win_rate,
                'profit_factor': profit_factor,
                'avg_win': avg_win,
                'avg_loss': avg_loss,
                'total_trades': len(self.trades),
                'winning_trades': len(winning_trades),
                'losing_trades': len(losing_trades),
                'total_commissions': total_commissions,
                'total_slippage': total_slippage,
                'final_value': self.total_value,
                'initial_capital': self.config.initial_capital
            }
            
        except Exception as e:
            logger.error(f"Error calculating performance metrics: {e}")
            return {'error': str(e)}


# Example strategy function
def example_moving_average_strategy(historical_data: pd.DataFrame, current_prices: Dict[str, float], 
                                  positions: Dict[str, Position]) -> Dict[str, Dict]:
    """Example moving average crossover strategy."""
    signals = {}
    
    if len(historical_data) < 50:  # Need enough data for moving averages
        return signals
    
    for symbol in current_prices.keys():
        if symbol in historical_data.columns:
            prices = historical_data[symbol].dropna()
            if len(prices) >= 50:
                ma_short = prices.rolling(10).mean().iloc[-1]
                ma_long = prices.rolling(50).mean().iloc[-1]
                current_price = current_prices[symbol]
                
                # Generate signals
                if ma_short > ma_long and (symbol not in positions or positions[symbol].quantity <= 0):
                    signals[symbol] = {'action': 'buy', 'quantity': 100}
                elif ma_short < ma_long and symbol in positions and positions[symbol].quantity > 0:
                    signals[symbol] = {'action': 'sell', 'quantity': positions[symbol].quantity}
    
    return signals
