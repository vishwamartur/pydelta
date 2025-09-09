"""
High-Frequency Trading Backtesting Engine.
Ultra-high performance backtesting with tick-level data processing.
"""
import asyncio
import time
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Callable, Any, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import deque, defaultdict
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import threading
import multiprocessing as mp
from numba import jit, njit
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


@dataclass
class HFTBacktestConfig:
    """Configuration for HFT backtesting parameters."""
    initial_capital: float = 1000000.0

    # Transaction costs (in basis points)
    maker_fee: float = 0.5      # 0.5 bps for maker orders
    taker_fee: float = 2.0      # 2.0 bps for taker orders

    # Market microstructure
    tick_size: float = 0.01     # Minimum price increment
    lot_size: float = 1.0       # Minimum quantity increment

    # Slippage modeling
    linear_slippage: float = 0.1        # Linear slippage coefficient (bps per $1M)
    sqrt_slippage: float = 0.5          # Square root slippage coefficient
    temporary_impact: float = 0.2       # Temporary market impact (bps)
    permanent_impact: float = 0.05      # Permanent market impact (bps)

    # Latency simulation
    processing_latency_us: float = 50.0     # Processing latency in microseconds
    network_latency_us: float = 200.0       # Network latency in microseconds
    exchange_latency_us: float = 100.0      # Exchange processing latency

    # Risk limits
    max_position_size: float = 100000.0     # Maximum position size
    max_daily_loss: float = 50000.0         # Maximum daily loss
    max_drawdown: float = 0.1               # Maximum drawdown (10%)

    # Performance settings
    parallel_processing: bool = True
    num_workers: int = mp.cpu_count()
    batch_size: int = 10000                 # Ticks per batch

    # Data quality
    filter_outliers: bool = True
    outlier_threshold: float = 5.0          # Standard deviations
    min_spread_bps: float = 1.0             # Minimum bid-ask spread


@dataclass
class HFTTickData:
    """Tick-level market data for HFT backtesting."""
    timestamp: float            # Unix timestamp with microsecond precision
    symbol: str
    price: float
    size: float
    side: str                   # 'buy' or 'sell'
    trade_id: Optional[str] = None
    exchange: Optional[str] = None

    # Level 2 data (optional)
    bid_price: Optional[float] = None
    ask_price: Optional[float] = None
    bid_size: Optional[float] = None
    ask_size: Optional[float] = None


@dataclass
class HFTTrade:
    """HFT trade record with microsecond precision."""
    timestamp: float            # Unix timestamp with microsecond precision
    symbol: str
    side: str                   # 'buy' or 'sell'
    quantity: float
    price: float

    # Execution details
    order_type: str             # 'market', 'limit', 'stop'
    is_maker: bool              # True if maker order, False if taker
    latency_us: float           # Total execution latency in microseconds

    # Costs
    commission: float
    slippage: float
    market_impact: float

    # P&L
    pnl: float = 0.0
    cumulative_pnl: float = 0.0

    # Market conditions
    spread_bps: float = 0.0     # Bid-ask spread at execution
    volume_ahead: float = 0.0   # Volume ahead in queue


@dataclass
class HFTPosition:
    """HFT position with detailed tracking."""
    symbol: str
    quantity: float = 0.0
    avg_price: float = 0.0
    market_value: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0

    # HFT specific
    inventory_risk: float = 0.0
    holding_time_ms: float = 0.0
    last_update: float = 0.0


@dataclass
class MarketState:
    """Market state at a point in time."""
    timestamp: float
    symbol: str

    # Best bid/offer
    bid_price: float
    ask_price: float
    bid_size: float
    ask_size: float

    # Market metrics
    mid_price: float
    spread_bps: float
    volatility: float = 0.0
    volume: float = 0.0

    # Order book depth (top 5 levels)
    bid_levels: List[Tuple[float, float]] = field(default_factory=list)
    ask_levels: List[Tuple[float, float]] = field(default_factory=list)


class TickProcessor:
    """High-performance tick data processor."""

    def __init__(self, config: HFTBacktestConfig):
        self.config = config
        self.market_states: Dict[str, MarketState] = {}
        self.price_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.volume_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))

    @staticmethod
    @njit
    def _calculate_volatility(prices: np.ndarray, window: int = 100) -> float:
        """Calculate rolling volatility using Numba for speed."""
        if len(prices) < window:
            return 0.0

        returns = np.diff(np.log(prices[-window:]))
        return np.std(returns) * np.sqrt(252 * 24 * 60 * 60)  # Annualized volatility

    def process_tick(self, tick: HFTTickData) -> MarketState:
        """Process individual tick and update market state."""
        symbol = tick.symbol

        # Update price history
        self.price_history[symbol].append(tick.price)
        self.volume_history[symbol].append(tick.size)

        # Calculate market metrics
        if len(self.price_history[symbol]) > 1:
            prices = np.array(list(self.price_history[symbol]))
            volatility = self._calculate_volatility(prices)
        else:
            volatility = 0.0

        # Create market state
        market_state = MarketState(
            timestamp=tick.timestamp,
            symbol=symbol,
            bid_price=tick.bid_price or tick.price - 0.01,
            ask_price=tick.ask_price or tick.price + 0.01,
            bid_size=tick.bid_size or 100.0,
            ask_size=tick.ask_size or 100.0,
            mid_price=tick.price,
            spread_bps=0.0,
            volatility=volatility,
            volume=tick.size
        )

        # Calculate spread
        if market_state.bid_price > 0 and market_state.ask_price > 0:
            market_state.spread_bps = (market_state.ask_price - market_state.bid_price) / market_state.mid_price * 10000

        self.market_states[symbol] = market_state
        return market_state


class HFTBacktestEngine:
    """High-frequency trading backtesting engine."""

    def __init__(self, config: HFTBacktestConfig = None):
        self.config = config or HFTBacktestConfig()

        # State tracking
        self.trades: List[HFTTrade] = []
        self.positions: Dict[str, HFTPosition] = {}
        self.cash = self.config.initial_capital
        self.total_value = self.config.initial_capital
        self.peak_value = self.config.initial_capital
        self.daily_pnl = 0.0

        # Performance tracking
        self.tick_count = 0
        self.processing_times: deque = deque(maxlen=10000)
        self.start_time = time.time()

        # Market data processor
        self.tick_processor = TickProcessor(self.config)

        # Threading
        self.executor = ThreadPoolExecutor(max_workers=self.config.num_workers)
        self.lock = threading.RLock()

        logger.info(f"HFT Backtesting engine initialized with ${self.config.initial_capital:,.2f}")

    def calculate_transaction_costs(self, trade: HFTTrade, market_state: MarketState) -> Dict[str, float]:
        """Calculate realistic HFT transaction costs."""
        trade_value = abs(trade.quantity) * trade.price

        # Commission based on maker/taker
        if trade.is_maker:
            commission = trade_value * (self.config.maker_fee / 10000)
        else:
            commission = trade_value * (self.config.taker_fee / 10000)

        # Slippage modeling
        volume_factor = abs(trade.quantity) / 1000000  # Scale by $1M
        linear_slippage = trade_value * (self.config.linear_slippage / 10000) * volume_factor
        sqrt_slippage = trade_value * (self.config.sqrt_slippage / 10000) * np.sqrt(volume_factor)
        total_slippage = linear_slippage + sqrt_slippage

        # Market impact
        temporary_impact = trade_value * (self.config.temporary_impact / 10000)
        permanent_impact = trade_value * (self.config.permanent_impact / 10000)
        total_impact = temporary_impact + permanent_impact

        return {
            'commission': commission,
            'slippage': total_slippage,
            'market_impact': total_impact,
            'total_cost': commission + total_slippage + total_impact
        }

    def simulate_execution_latency(self, order_type: str) -> float:
        """Simulate realistic execution latency."""
        base_latency = (
            self.config.processing_latency_us +
            self.config.network_latency_us +
            self.config.exchange_latency_us
        )

        # Add randomness and order type effects
        if order_type == 'market':
            latency_factor = 1.0
        elif order_type == 'limit':
            latency_factor = 1.2  # Slightly higher for limit orders
        else:
            latency_factor = 1.5  # Higher for complex orders

        # Add random jitter (±20%)
        jitter = np.random.uniform(0.8, 1.2)

        return base_latency * latency_factor * jitter

    def execute_trade(self, symbol: str, side: str, quantity: float,
                     order_type: str = 'market', is_maker: bool = False) -> Optional[HFTTrade]:
        """Execute a trade with realistic HFT conditions."""
        with self.lock:
            # Get current market state
            if symbol not in self.tick_processor.market_states:
                logger.warning(f"No market state available for {symbol}")
                return None

            market_state = self.tick_processor.market_states[symbol]

            # Determine execution price
            if order_type == 'market':
                if side == 'buy':
                    execution_price = market_state.ask_price
                else:
                    execution_price = market_state.bid_price
            else:  # limit order
                execution_price = market_state.mid_price

            # Create trade record
            trade = HFTTrade(
                timestamp=market_state.timestamp,
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=execution_price,
                order_type=order_type,
                is_maker=is_maker,
                latency_us=self.simulate_execution_latency(order_type),
                commission=0.0,
                slippage=0.0,
                market_impact=0.0,
                spread_bps=market_state.spread_bps
            )

            # Calculate transaction costs
            costs = self.calculate_transaction_costs(trade, market_state)
            trade.commission = costs['commission']
            trade.slippage = costs['slippage']
            trade.market_impact = costs['market_impact']

            # Update position
            self.update_position(trade)

            # Add to trades list
            self.trades.append(trade)

            logger.debug(f"Executed {side} {quantity} {symbol} at {execution_price:.4f}")
            return trade

    def update_position(self, trade: HFTTrade):
        """Update position based on trade."""
        symbol = trade.symbol

        if symbol not in self.positions:
            self.positions[symbol] = HFTPosition(symbol=symbol)

        position = self.positions[symbol]

        # Calculate P&L for closing trades
        if trade.side == 'sell' and position.quantity > 0:
            # Closing long position
            close_quantity = min(trade.quantity, position.quantity)
            trade.pnl = close_quantity * (trade.price - position.avg_price)
            position.realized_pnl += trade.pnl

        elif trade.side == 'buy' and position.quantity < 0:
            # Closing short position
            close_quantity = min(trade.quantity, abs(position.quantity))
            trade.pnl = close_quantity * (position.avg_price - trade.price)
            position.realized_pnl += trade.pnl

        # Update position quantity and average price
        if trade.side == 'buy':
            new_quantity = position.quantity + trade.quantity
            if new_quantity != 0:
                position.avg_price = ((position.quantity * position.avg_price) +
                                    (trade.quantity * trade.price)) / new_quantity
            position.quantity = new_quantity
        else:  # sell
            position.quantity -= trade.quantity
            if position.quantity == 0:
                position.avg_price = 0.0

        # Update cash
        trade_value = trade.quantity * trade.price
        total_cost = trade.commission + trade.slippage + trade.market_impact

        if trade.side == 'buy':
            self.cash -= (trade_value + total_cost)
        else:
            self.cash += (trade_value - total_cost)

        position.last_update = trade.timestamp

    def process_tick_batch(self, tick_batch: List[HFTTickData],
                          strategy_func: Callable) -> List[HFTTrade]:
        """Process a batch of ticks with strategy."""
        trades = []

        for tick in tick_batch:
            start_time = time.perf_counter()

            # Process tick
            market_state = self.tick_processor.process_tick(tick)

            # Generate signals
            signals = strategy_func(market_state, self.positions)

            # Execute trades based on signals
            if signals:
                for signal in signals:
                    if 'symbol' in signal and 'side' in signal and 'quantity' in signal:
                        trade = self.execute_trade(
                            symbol=signal['symbol'],
                            side=signal['side'],
                            quantity=signal['quantity'],
                            order_type=signal.get('order_type', 'market'),
                            is_maker=signal.get('is_maker', False)
                        )
                        if trade:
                            trades.append(trade)

            # Update performance tracking
            processing_time = (time.perf_counter() - start_time) * 1000000  # microseconds
            self.processing_times.append(processing_time)
            self.tick_count += 1

        return trades

    async def run_backtest_async(self, tick_data: List[HFTTickData],
                               strategy_func: Callable) -> Dict[str, Any]:
        """Run HFT backtest asynchronously with high performance."""
        logger.info(f"Starting HFT backtest with {len(tick_data):,} ticks")

        # Reset state
        self.trades.clear()
        self.positions.clear()
        self.cash = self.config.initial_capital
        self.total_value = self.config.initial_capital
        self.peak_value = self.config.initial_capital
        self.tick_count = 0
        self.processing_times.clear()

        start_time = time.time()

        if self.config.parallel_processing and len(tick_data) > self.config.batch_size:
            # Process in parallel batches
            batches = [tick_data[i:i + self.config.batch_size]
                      for i in range(0, len(tick_data), self.config.batch_size)]

            # Process batches in parallel
            futures = []
            for batch in batches:
                future = self.executor.submit(self.process_tick_batch, batch, strategy_func)
                futures.append(future)

            # Collect results
            for future in futures:
                batch_trades = future.result()
                self.trades.extend(batch_trades)
        else:
            # Sequential processing
            self.process_tick_batch(tick_data, strategy_func)

        # Calculate final performance
        end_time = time.time()
        total_time = end_time - start_time

        # Update portfolio value
        self.update_portfolio_value()

        # Calculate performance metrics
        performance = self.calculate_hft_performance_metrics(total_time)

        logger.info(f"HFT backtest completed in {total_time:.2f}s. "
                   f"Processed {self.tick_count:,} ticks at {self.tick_count/total_time:,.0f} ticks/sec")

        return performance

    def update_portfolio_value(self):
        """Update total portfolio value."""
        portfolio_value = self.cash

        for symbol, position in self.positions.items():
            if symbol in self.tick_processor.market_states:
                market_state = self.tick_processor.market_states[symbol]
                position.market_value = position.quantity * market_state.mid_price
                position.unrealized_pnl = position.quantity * (market_state.mid_price - position.avg_price)
                portfolio_value += position.market_value

        self.total_value = portfolio_value
        if self.total_value > self.peak_value:
            self.peak_value = self.total_value

    def calculate_hft_performance_metrics(self, total_time: float) -> Dict[str, Any]:
        """Calculate comprehensive HFT performance metrics."""
        try:
            if not self.trades:
                return {'error': 'No trades executed'}

            # Basic performance
            total_return = (self.total_value - self.config.initial_capital) / self.config.initial_capital
            total_pnl = sum(trade.pnl for trade in self.trades)

            # Trade analysis
            winning_trades = [t for t in self.trades if t.pnl > 0]
            losing_trades = [t for t in self.trades if t.pnl < 0]

            win_rate = len(winning_trades) / len(self.trades) if self.trades else 0
            avg_win = np.mean([t.pnl for t in winning_trades]) if winning_trades else 0
            avg_loss = np.mean([abs(t.pnl) for t in losing_trades]) if losing_trades else 0
            profit_factor = (sum(t.pnl for t in winning_trades) /
                           sum(abs(t.pnl) for t in losing_trades)) if losing_trades else float('inf')

            # HFT specific metrics
            avg_holding_time = np.mean([p.holding_time_ms for p in self.positions.values()
                                     if p.holding_time_ms > 0]) if self.positions else 0

            # Latency metrics
            avg_latency = np.mean([t.latency_us for t in self.trades])
            p95_latency = np.percentile([t.latency_us for t in self.trades], 95)
            p99_latency = np.percentile([t.latency_us for t in self.trades], 99)

            # Processing performance
            avg_processing_time = np.mean(list(self.processing_times)) if self.processing_times else 0
            ticks_per_second = self.tick_count / total_time if total_time > 0 else 0

            # Transaction costs
            total_commissions = sum(t.commission for t in self.trades)
            total_slippage = sum(t.slippage for t in self.trades)
            total_market_impact = sum(t.market_impact for t in self.trades)

            # Risk metrics
            drawdown = (self.peak_value - self.total_value) / self.peak_value if self.peak_value > 0 else 0

            # Sharpe ratio (simplified for HFT)
            if self.trades:
                trade_returns = [t.pnl / self.config.initial_capital for t in self.trades]
                sharpe_ratio = np.mean(trade_returns) / np.std(trade_returns) if np.std(trade_returns) > 0 else 0
                sharpe_ratio *= np.sqrt(len(self.trades))  # Annualized
            else:
                sharpe_ratio = 0

            return {
                # Performance
                'total_return': total_return,
                'total_pnl': total_pnl,
                'sharpe_ratio': sharpe_ratio,
                'max_drawdown': drawdown,

                # Trade statistics
                'total_trades': len(self.trades),
                'winning_trades': len(winning_trades),
                'losing_trades': len(losing_trades),
                'win_rate': win_rate,
                'profit_factor': profit_factor,
                'avg_win': avg_win,
                'avg_loss': avg_loss,

                # HFT metrics
                'avg_holding_time_ms': avg_holding_time,
                'avg_latency_us': avg_latency,
                'p95_latency_us': p95_latency,
                'p99_latency_us': p99_latency,

                # Processing performance
                'ticks_processed': self.tick_count,
                'ticks_per_second': ticks_per_second,
                'avg_processing_time_us': avg_processing_time,
                'total_time_seconds': total_time,

                # Costs
                'total_commissions': total_commissions,
                'total_slippage': total_slippage,
                'total_market_impact': total_market_impact,
                'total_transaction_costs': total_commissions + total_slippage + total_market_impact,

                # Final values
                'final_value': self.total_value,
                'initial_capital': self.config.initial_capital,
                'cash_remaining': self.cash
            }

        except Exception as e:
            logger.error(f"Error calculating HFT performance metrics: {e}")
            return {'error': str(e)}


# Sample HFT Strategies

def market_making_strategy(market_state: MarketState, positions: Dict[str, HFTPosition]) -> List[Dict]:
    """Simple market making strategy."""
    signals = []
    symbol = market_state.symbol

    # Only trade if spread is reasonable
    if market_state.spread_bps < 1.0 or market_state.spread_bps > 50.0:
        return signals

    # Get current position
    position = positions.get(symbol, HFTPosition(symbol=symbol))

    # Market making logic
    if abs(position.quantity) < 1000:  # Position limit
        # Place both bid and ask orders
        signals.append({
            'symbol': symbol,
            'side': 'buy',
            'quantity': 100,
            'order_type': 'limit',
            'is_maker': True
        })
        signals.append({
            'symbol': symbol,
            'side': 'sell',
            'quantity': 100,
            'order_type': 'limit',
            'is_maker': True
        })

    return signals


def momentum_strategy(market_state: MarketState, positions: Dict[str, HFTPosition]) -> List[Dict]:
    """Simple momentum strategy based on price movement."""
    signals = []
    symbol = market_state.symbol

    # Need price history for momentum
    # This is a simplified version - in practice, you'd maintain price history

    # Simple momentum signal based on spread
    if market_state.spread_bps < 5.0:  # Only trade in liquid markets
        position = positions.get(symbol, HFTPosition(symbol=symbol))

        # Momentum logic (simplified)
        if market_state.volatility > 0.001 and abs(position.quantity) < 500:
            if market_state.volume > 1000:  # High volume
                signals.append({
                    'symbol': symbol,
                    'side': 'buy',
                    'quantity': 50,
                    'order_type': 'market',
                    'is_maker': False
                })

    return signals


def mean_reversion_strategy(market_state: MarketState, positions: Dict[str, HFTPosition]) -> List[Dict]:
    """Simple mean reversion strategy."""
    signals = []
    symbol = market_state.symbol

    # Mean reversion based on spread
    if market_state.spread_bps > 10.0:  # Wide spread indicates potential reversion
        position = positions.get(symbol, HFTPosition(symbol=symbol))

        if abs(position.quantity) < 200:
            # Trade towards the middle
            signals.append({
                'symbol': symbol,
                'side': 'buy',
                'quantity': 25,
                'order_type': 'limit',
                'is_maker': True
            })

    return signals


# Global instance
hft_backtest_engine = HFTBacktestEngine()