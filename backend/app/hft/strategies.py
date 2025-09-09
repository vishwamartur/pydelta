"""
High-Frequency Trading Strategy Engine.
Advanced HFT strategies with microsecond-level decision making.
"""
import time
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from collections import deque, defaultdict
import asyncio
import threading
import warnings
warnings.filterwarnings('ignore')

from .market_data import TickData, Level2Data, MarketMicrostructure
from .order_book import OrderSide, order_book_engine
from .execution import ExecutionOrder, ExecutionAlgorithm, hft_execution_engine

import structlog
logger = structlog.get_logger(__name__)


class StrategyType(Enum):
    """HFT strategy types."""
    MARKET_MAKING = "market_making"
    ARBITRAGE = "arbitrage"
    MOMENTUM = "momentum"
    MEAN_REVERSION = "mean_reversion"
    STATISTICAL_ARBITRAGE = "statistical_arbitrage"
    LATENCY_ARBITRAGE = "latency_arbitrage"


@dataclass
class Signal:
    """Trading signal."""
    symbol: str
    timestamp: float
    signal_type: str
    strength: float  # -1.0 to 1.0
    confidence: float  # 0.0 to 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_buy_signal(self) -> bool:
        """Check if signal is bullish."""
        return self.strength > 0
    
    @property
    def is_sell_signal(self) -> bool:
        """Check if signal is bearish."""
        return self.strength < 0


class BaseHFTStrategy:
    """Base class for HFT strategies."""
    
    def __init__(self, name: str, symbols: List[str]):
        self.name = name
        self.symbols = symbols
        self.is_active = False
        self.positions: Dict[str, float] = {symbol: 0.0 for symbol in symbols}
        self.pnl = 0.0
        
        # Strategy parameters
        self.max_position = 1000.0
        self.risk_limit = 10000.0
        
        # Performance tracking
        self.signals_generated = 0
        self.trades_executed = 0
        self.start_time = time.time()
        
    def on_tick(self, tick: TickData) -> List[Signal]:
        """Process tick data and generate signals."""
        raise NotImplementedError
    
    def on_level2(self, level2: Level2Data) -> List[Signal]:
        """Process Level 2 data and generate signals."""
        raise NotImplementedError
    
    def on_signal(self, signal: Signal) -> Optional[ExecutionOrder]:
        """Process signal and generate execution order."""
        raise NotImplementedError
    
    def get_position(self, symbol: str) -> float:
        """Get current position for symbol."""
        return self.positions.get(symbol, 0.0)
    
    def update_position(self, symbol: str, size: float, side: OrderSide):
        """Update position from trade."""
        if side == OrderSide.BUY:
            self.positions[symbol] += size
        else:
            self.positions[symbol] -= size
    
    def can_trade(self, symbol: str, size: float, side: OrderSide) -> bool:
        """Check if trade is within risk limits."""
        current_pos = self.get_position(symbol)
        
        if side == OrderSide.BUY:
            new_pos = current_pos + size
        else:
            new_pos = current_pos - size
        
        return abs(new_pos) <= self.max_position
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get strategy performance metrics."""
        uptime = time.time() - self.start_time
        
        return {
            'name': self.name,
            'symbols': self.symbols,
            'is_active': self.is_active,
            'uptime_seconds': uptime,
            'signals_generated': self.signals_generated,
            'trades_executed': self.trades_executed,
            'signals_per_second': self.signals_generated / uptime if uptime > 0 else 0,
            'current_positions': self.positions.copy(),
            'total_position_value': sum(abs(pos) for pos in self.positions.values()),
            'pnl': self.pnl
        }


class MarketMakingStrategy(BaseHFTStrategy):
    """Market making strategy."""
    
    def __init__(self, symbols: List[str], spread_target: float = 0.001):
        super().__init__("MarketMaking", symbols)
        self.spread_target = spread_target
        self.inventory_skew_factor = 0.0005
        self.quote_size = 100.0
        
        # Track quotes
        self.active_quotes: Dict[str, Dict[str, str]] = {}  # symbol -> {bid_id, ask_id}
        
    def on_tick(self, tick: TickData) -> List[Signal]:
        """Market makers typically don't react to individual ticks."""
        return []
    
    def on_level2(self, level2: Level2Data) -> List[Signal]:
        """Generate market making signals based on order book."""
        signals = []
        
        if not level2.mid_price:
            return signals
        
        # Check if we should update quotes
        symbol = level2.symbol
        current_pos = self.get_position(symbol)
        
        # Calculate inventory skew
        inventory_ratio = current_pos / self.max_position
        skew = inventory_ratio * self.inventory_skew_factor
        
        # Target bid/ask prices
        half_spread = self.spread_target / 2
        bid_price = level2.mid_price - half_spread - skew
        ask_price = level2.mid_price + half_spread - skew
        
        # Generate signals for both sides
        if abs(current_pos - self.quote_size) < self.max_position:
            bid_signal = Signal(
                symbol=symbol,
                timestamp=level2.timestamp,
                signal_type="market_making_bid",
                strength=0.5,
                confidence=0.8,
                metadata={
                    'target_price': bid_price,
                    'size': self.quote_size,
                    'inventory_skew': skew
                }
            )
            signals.append(bid_signal)
        
        if abs(current_pos + self.quote_size) < self.max_position:
            ask_signal = Signal(
                symbol=symbol,
                timestamp=level2.timestamp,
                signal_type="market_making_ask",
                strength=-0.5,
                confidence=0.8,
                metadata={
                    'target_price': ask_price,
                    'size': self.quote_size,
                    'inventory_skew': skew
                }
            )
            signals.append(ask_signal)
        
        self.signals_generated += len(signals)
        return signals
    
    def on_signal(self, signal: Signal) -> Optional[ExecutionOrder]:
        """Convert market making signal to execution order."""
        if not signal.signal_type.startswith("market_making"):
            return None
        
        side = OrderSide.BUY if signal.is_buy_signal else OrderSide.SELL
        
        execution_order = ExecutionOrder(
            order_id=f"mm_{signal.symbol}_{int(signal.timestamp * 1000000)}",
            symbol=signal.symbol,
            side=side,
            total_size=signal.metadata['size'],
            algorithm=ExecutionAlgorithm.MARKET_MAKING,
            price_limit=signal.metadata['target_price']
        )
        
        return execution_order


class MomentumStrategy(BaseHFTStrategy):
    """Momentum-based HFT strategy."""
    
    def __init__(self, symbols: List[str], lookback_ticks: int = 100):
        super().__init__("Momentum", symbols)
        self.lookback_ticks = lookback_ticks
        self.price_history: Dict[str, deque] = {symbol: deque(maxlen=lookback_ticks) for symbol in symbols}
        self.momentum_threshold = 0.0005  # 0.05% price movement
        
    def on_tick(self, tick: TickData) -> List[Signal]:
        """Generate momentum signals from tick data."""
        signals = []
        symbol = tick.symbol
        
        # Update price history
        self.price_history[symbol].append(tick.price)
        
        if len(self.price_history[symbol]) < 10:
            return signals
        
        # Calculate short-term momentum
        prices = list(self.price_history[symbol])
        short_momentum = (prices[-1] - prices[-5]) / prices[-5]
        medium_momentum = (prices[-1] - prices[-10]) / prices[-10]
        
        # Generate signal if momentum exceeds threshold
        if abs(short_momentum) > self.momentum_threshold:
            strength = np.tanh(short_momentum / self.momentum_threshold)  # Normalize to [-1, 1]
            confidence = min(0.9, abs(short_momentum) / self.momentum_threshold)
            
            signal = Signal(
                symbol=symbol,
                timestamp=tick.timestamp,
                signal_type="momentum",
                strength=strength,
                confidence=confidence,
                metadata={
                    'short_momentum': short_momentum,
                    'medium_momentum': medium_momentum,
                    'price': tick.price
                }
            )
            signals.append(signal)
            self.signals_generated += 1
        
        return signals
    
    def on_level2(self, level2: Level2Data) -> List[Signal]:
        """Momentum strategy focuses on tick data."""
        return []
    
    def on_signal(self, signal: Signal) -> Optional[ExecutionOrder]:
        """Convert momentum signal to execution order."""
        if signal.signal_type != "momentum":
            return None
        
        if signal.confidence < 0.6:
            return None
        
        side = OrderSide.BUY if signal.is_buy_signal else OrderSide.SELL
        size = min(500.0, abs(signal.strength) * 1000.0)  # Size based on signal strength
        
        if not self.can_trade(signal.symbol, size, side):
            return None
        
        execution_order = ExecutionOrder(
            order_id=f"momentum_{signal.symbol}_{int(signal.timestamp * 1000000)}",
            symbol=signal.symbol,
            side=side,
            total_size=size,
            algorithm=ExecutionAlgorithm.SNIPER,  # Fast execution for momentum
            time_horizon=5  # 5 seconds
        )
        
        return execution_order


class MeanReversionStrategy(BaseHFTStrategy):
    """Mean reversion HFT strategy."""
    
    def __init__(self, symbols: List[str], lookback_period: int = 200):
        super().__init__("MeanReversion", symbols)
        self.lookback_period = lookback_period
        self.price_history: Dict[str, deque] = {symbol: deque(maxlen=lookback_period) for symbol in symbols}
        self.reversion_threshold = 2.0  # Z-score threshold
        
    def on_tick(self, tick: TickData) -> List[Signal]:
        """Generate mean reversion signals."""
        signals = []
        symbol = tick.symbol
        
        # Update price history
        self.price_history[symbol].append(tick.price)
        
        if len(self.price_history[symbol]) < 50:
            return signals
        
        # Calculate z-score
        prices = np.array(list(self.price_history[symbol]))
        mean_price = np.mean(prices)
        std_price = np.std(prices)
        
        if std_price == 0:
            return signals
        
        z_score = (tick.price - mean_price) / std_price
        
        # Generate signal if z-score exceeds threshold
        if abs(z_score) > self.reversion_threshold:
            # Mean reversion: sell when price is too high, buy when too low
            strength = -np.tanh(z_score / self.reversion_threshold)  # Opposite of momentum
            confidence = min(0.9, abs(z_score) / self.reversion_threshold)
            
            signal = Signal(
                symbol=symbol,
                timestamp=tick.timestamp,
                signal_type="mean_reversion",
                strength=strength,
                confidence=confidence,
                metadata={
                    'z_score': z_score,
                    'mean_price': mean_price,
                    'current_price': tick.price
                }
            )
            signals.append(signal)
            self.signals_generated += 1
        
        return signals
    
    def on_level2(self, level2: Level2Data) -> List[Signal]:
        """Mean reversion strategy focuses on tick data."""
        return []
    
    def on_signal(self, signal: Signal) -> Optional[ExecutionOrder]:
        """Convert mean reversion signal to execution order."""
        if signal.signal_type != "mean_reversion":
            return None
        
        if signal.confidence < 0.7:
            return None
        
        side = OrderSide.BUY if signal.is_buy_signal else OrderSide.SELL
        size = min(300.0, signal.confidence * 500.0)  # Size based on confidence
        
        if not self.can_trade(signal.symbol, size, side):
            return None
        
        execution_order = ExecutionOrder(
            order_id=f"meanrev_{signal.symbol}_{int(signal.timestamp * 1000000)}",
            symbol=signal.symbol,
            side=side,
            total_size=size,
            algorithm=ExecutionAlgorithm.TWAP,  # Gradual execution for mean reversion
            time_horizon=30  # 30 seconds
        )
        
        return execution_order


class StatisticalArbitrageStrategy(BaseHFTStrategy):
    """Statistical arbitrage strategy."""
    
    def __init__(self, symbol_pairs: List[Tuple[str, str]]):
        symbols = list(set([s for pair in symbol_pairs for s in pair]))
        super().__init__("StatisticalArbitrage", symbols)
        self.symbol_pairs = symbol_pairs
        self.price_history: Dict[str, deque] = {symbol: deque(maxlen=500) for symbol in symbols}
        self.spread_threshold = 2.0  # Z-score threshold for spread
        
    def calculate_spread_zscore(self, symbol1: str, symbol2: str) -> Optional[float]:
        """Calculate z-score of price spread between two symbols."""
        if (len(self.price_history[symbol1]) < 100 or 
            len(self.price_history[symbol2]) < 100):
            return None
        
        prices1 = np.array(list(self.price_history[symbol1]))
        prices2 = np.array(list(self.price_history[symbol2]))
        
        # Calculate spread (ratio)
        spreads = prices1 / prices2
        current_spread = spreads[-1]
        
        # Z-score of current spread
        mean_spread = np.mean(spreads)
        std_spread = np.std(spreads)
        
        if std_spread == 0:
            return None
        
        return (current_spread - mean_spread) / std_spread
    
    def on_tick(self, tick: TickData) -> List[Signal]:
        """Generate statistical arbitrage signals."""
        signals = []
        symbol = tick.symbol
        
        # Update price history
        self.price_history[symbol].append(tick.price)
        
        # Check all pairs involving this symbol
        for symbol1, symbol2 in self.symbol_pairs:
            if symbol not in [symbol1, symbol2]:
                continue
            
            z_score = self.calculate_spread_zscore(symbol1, symbol2)
            if z_score is None or abs(z_score) < self.spread_threshold:
                continue
            
            # Generate pair trade signals
            if z_score > self.spread_threshold:
                # Spread too high: sell symbol1, buy symbol2
                sell_signal = Signal(
                    symbol=symbol1,
                    timestamp=tick.timestamp,
                    signal_type="stat_arb_sell",
                    strength=-0.8,
                    confidence=min(0.9, abs(z_score) / self.spread_threshold),
                    metadata={'pair': (symbol1, symbol2), 'z_score': z_score}
                )
                buy_signal = Signal(
                    symbol=symbol2,
                    timestamp=tick.timestamp,
                    signal_type="stat_arb_buy",
                    strength=0.8,
                    confidence=min(0.9, abs(z_score) / self.spread_threshold),
                    metadata={'pair': (symbol1, symbol2), 'z_score': z_score}
                )
                signals.extend([sell_signal, buy_signal])
                
            elif z_score < -self.spread_threshold:
                # Spread too low: buy symbol1, sell symbol2
                buy_signal = Signal(
                    symbol=symbol1,
                    timestamp=tick.timestamp,
                    signal_type="stat_arb_buy",
                    strength=0.8,
                    confidence=min(0.9, abs(z_score) / self.spread_threshold),
                    metadata={'pair': (symbol1, symbol2), 'z_score': z_score}
                )
                sell_signal = Signal(
                    symbol=symbol2,
                    timestamp=tick.timestamp,
                    signal_type="stat_arb_sell",
                    strength=-0.8,
                    confidence=min(0.9, abs(z_score) / self.spread_threshold),
                    metadata={'pair': (symbol1, symbol2), 'z_score': z_score}
                )
                signals.extend([buy_signal, sell_signal])
            
            self.signals_generated += len(signals)
        
        return signals
    
    def on_level2(self, level2: Level2Data) -> List[Signal]:
        """Statistical arbitrage focuses on tick data."""
        return []
    
    def on_signal(self, signal: Signal) -> Optional[ExecutionOrder]:
        """Convert statistical arbitrage signal to execution order."""
        if not signal.signal_type.startswith("stat_arb"):
            return None
        
        if signal.confidence < 0.8:
            return None
        
        side = OrderSide.BUY if signal.is_buy_signal else OrderSide.SELL
        size = 200.0  # Fixed size for pair trades
        
        if not self.can_trade(signal.symbol, size, side):
            return None
        
        execution_order = ExecutionOrder(
            order_id=f"statarb_{signal.symbol}_{int(signal.timestamp * 1000000)}",
            symbol=signal.symbol,
            side=side,
            total_size=size,
            algorithm=ExecutionAlgorithm.ICEBERG,  # Hidden execution
            slice_size=50.0,  # Small slices
            time_horizon=60  # 1 minute
        )
        
        return execution_order


class HFTStrategyEngine:
    """Engine managing multiple HFT strategies."""
    
    def __init__(self):
        self.strategies: Dict[str, BaseHFTStrategy] = {}
        self.is_running = False
        self.signal_queue: deque = deque(maxlen=10000)
        
        # Performance tracking
        self.total_signals = 0
        self.total_orders = 0
        
    def add_strategy(self, strategy: BaseHFTStrategy):
        """Add strategy to engine."""
        self.strategies[strategy.name] = strategy
        logger.info(f"Added HFT strategy: {strategy.name}")
    
    def remove_strategy(self, strategy_name: str):
        """Remove strategy from engine."""
        if strategy_name in self.strategies:
            self.strategies[strategy_name].is_active = False
            del self.strategies[strategy_name]
            logger.info(f"Removed HFT strategy: {strategy_name}")
    
    def activate_strategy(self, strategy_name: str):
        """Activate strategy."""
        if strategy_name in self.strategies:
            self.strategies[strategy_name].is_active = True
            logger.info(f"Activated HFT strategy: {strategy_name}")
    
    def deactivate_strategy(self, strategy_name: str):
        """Deactivate strategy."""
        if strategy_name in self.strategies:
            self.strategies[strategy_name].is_active = False
            logger.info(f"Deactivated HFT strategy: {strategy_name}")
    
    async def process_tick(self, tick: TickData):
        """Process tick data through all strategies."""
        for strategy in self.strategies.values():
            if not strategy.is_active or tick.symbol not in strategy.symbols:
                continue
            
            try:
                signals = strategy.on_tick(tick)
                for signal in signals:
                    self.signal_queue.append(signal)
                    self.total_signals += 1
                    
                    # Process signal immediately for HFT
                    execution_order = strategy.on_signal(signal)
                    if execution_order:
                        hft_execution_engine.submit_execution_order(execution_order)
                        self.total_orders += 1
                        
            except Exception as e:
                logger.error(f"Error processing tick in strategy {strategy.name}: {e}")
    
    async def process_level2(self, level2: Level2Data):
        """Process Level 2 data through all strategies."""
        for strategy in self.strategies.values():
            if not strategy.is_active or level2.symbol not in strategy.symbols:
                continue
            
            try:
                signals = strategy.on_level2(level2)
                for signal in signals:
                    self.signal_queue.append(signal)
                    self.total_signals += 1
                    
                    # Process signal immediately for HFT
                    execution_order = strategy.on_signal(signal)
                    if execution_order:
                        hft_execution_engine.submit_execution_order(execution_order)
                        self.total_orders += 1
                        
            except Exception as e:
                logger.error(f"Error processing Level 2 in strategy {strategy.name}: {e}")
    
    def get_strategy_performance(self) -> Dict[str, Dict[str, Any]]:
        """Get performance metrics for all strategies."""
        return {name: strategy.get_performance_metrics() 
                for name, strategy in self.strategies.items()}
    
    def get_engine_statistics(self) -> Dict[str, Any]:
        """Get engine statistics."""
        active_strategies = len([s for s in self.strategies.values() if s.is_active])
        
        return {
            'total_strategies': len(self.strategies),
            'active_strategies': active_strategies,
            'total_signals_generated': self.total_signals,
            'total_orders_submitted': self.total_orders,
            'signal_queue_size': len(self.signal_queue),
            'strategy_types': list(set(type(s).__name__ for s in self.strategies.values()))
        }
    
    def start(self):
        """Start strategy engine."""
        self.is_running = True
        logger.info("HFT Strategy Engine started")
    
    def stop(self):
        """Stop strategy engine."""
        self.is_running = False
        for strategy in self.strategies.values():
            strategy.is_active = False
        logger.info("HFT Strategy Engine stopped")


# Global instance
hft_strategy_engine = HFTStrategyEngine()
