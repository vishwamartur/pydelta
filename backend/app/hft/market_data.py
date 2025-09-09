"""
High-Frequency Market Data Engine.
Real-time tick-level data processing with sub-millisecond latency.
"""
import asyncio
import time
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Callable, Deque
from collections import deque, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import threading
from concurrent.futures import ThreadPoolExecutor
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


@dataclass
class TickData:
    """Individual tick data structure."""
    symbol: str
    timestamp: float  # Unix timestamp with microsecond precision
    price: float
    size: float
    side: str  # 'buy' or 'sell'
    trade_id: Optional[str] = None
    sequence: Optional[int] = None
    
    def __post_init__(self):
        """Validate tick data."""
        if self.price <= 0:
            raise ValueError("Price must be positive")
        if self.size <= 0:
            raise ValueError("Size must be positive")
        if self.side not in ['buy', 'sell']:
            raise ValueError("Side must be 'buy' or 'sell'")


@dataclass
class Level2Data:
    """Level 2 order book data."""
    symbol: str
    timestamp: float
    bids: List[Tuple[float, float]]  # [(price, size), ...]
    asks: List[Tuple[float, float]]  # [(price, size), ...]
    sequence: Optional[int] = None
    
    @property
    def best_bid(self) -> Optional[Tuple[float, float]]:
        """Get best bid (highest price)."""
        return self.bids[0] if self.bids else None
    
    @property
    def best_ask(self) -> Optional[Tuple[float, float]]:
        """Get best ask (lowest price)."""
        return self.asks[0] if self.asks else None
    
    @property
    def spread(self) -> Optional[float]:
        """Calculate bid-ask spread."""
        if self.best_bid and self.best_ask:
            return self.best_ask[0] - self.best_bid[0]
        return None
    
    @property
    def mid_price(self) -> Optional[float]:
        """Calculate mid price."""
        if self.best_bid and self.best_ask:
            return (self.best_bid[0] + self.best_ask[0]) / 2
        return None


@dataclass
class MarketMicrostructure:
    """Market microstructure metrics."""
    symbol: str
    timestamp: float
    
    # Spread metrics
    bid_ask_spread: float = 0.0
    relative_spread: float = 0.0
    effective_spread: float = 0.0
    
    # Depth metrics
    bid_depth: float = 0.0
    ask_depth: float = 0.0
    total_depth: float = 0.0
    
    # Flow metrics
    order_flow_imbalance: float = 0.0
    trade_intensity: float = 0.0
    price_impact: float = 0.0
    
    # Volatility metrics
    realized_volatility: float = 0.0
    microstructure_noise: float = 0.0


class TickBuffer:
    """High-performance circular buffer for tick data."""
    
    def __init__(self, max_size: int = 100000):
        self.max_size = max_size
        self.buffer: Deque[TickData] = deque(maxlen=max_size)
        self.lock = threading.RLock()
        
    def add_tick(self, tick: TickData):
        """Add tick to buffer (thread-safe)."""
        with self.lock:
            self.buffer.append(tick)
    
    def get_recent_ticks(self, count: int) -> List[TickData]:
        """Get most recent ticks."""
        with self.lock:
            return list(self.buffer)[-count:] if count <= len(self.buffer) else list(self.buffer)
    
    def get_ticks_since(self, timestamp: float) -> List[TickData]:
        """Get ticks since timestamp."""
        with self.lock:
            return [tick for tick in self.buffer if tick.timestamp >= timestamp]
    
    def clear(self):
        """Clear buffer."""
        with self.lock:
            self.buffer.clear()


class MarketDataProcessor:
    """Process market data for HFT strategies."""
    
    def __init__(self, window_size: int = 1000):
        self.window_size = window_size
        self.tick_buffers: Dict[str, TickBuffer] = {}
        self.level2_data: Dict[str, Level2Data] = {}
        self.microstructure_metrics: Dict[str, MarketMicrostructure] = {}
        
    def process_tick(self, tick: TickData) -> Dict[str, Any]:
        """Process individual tick and update metrics."""
        symbol = tick.symbol
        
        # Initialize buffer if needed
        if symbol not in self.tick_buffers:
            self.tick_buffers[symbol] = TickBuffer()
        
        # Add tick to buffer
        self.tick_buffers[symbol].add_tick(tick)
        
        # Calculate real-time metrics
        metrics = self._calculate_tick_metrics(symbol, tick)
        
        return {
            'tick': tick,
            'metrics': metrics,
            'processing_time': time.time()
        }
    
    def process_level2(self, level2: Level2Data) -> Dict[str, Any]:
        """Process Level 2 order book data."""
        symbol = level2.symbol
        self.level2_data[symbol] = level2
        
        # Calculate microstructure metrics
        microstructure = self._calculate_microstructure_metrics(symbol, level2)
        self.microstructure_metrics[symbol] = microstructure
        
        return {
            'level2': level2,
            'microstructure': microstructure,
            'processing_time': time.time()
        }
    
    def _calculate_tick_metrics(self, symbol: str, current_tick: TickData) -> Dict[str, float]:
        """Calculate real-time tick-level metrics."""
        recent_ticks = self.tick_buffers[symbol].get_recent_ticks(100)
        
        if len(recent_ticks) < 2:
            return {'trade_intensity': 0.0, 'price_momentum': 0.0}
        
        # Trade intensity (trades per second)
        time_window = 1.0  # 1 second
        recent_time = current_tick.timestamp - time_window
        recent_trades = [t for t in recent_ticks if t.timestamp >= recent_time]
        trade_intensity = len(recent_trades) / time_window
        
        # Price momentum
        prices = [t.price for t in recent_ticks[-10:]]
        if len(prices) >= 2:
            price_momentum = (prices[-1] - prices[0]) / prices[0]
        else:
            price_momentum = 0.0
        
        # Volume-weighted average price (VWAP)
        total_value = sum(t.price * t.size for t in recent_ticks[-20:])
        total_volume = sum(t.size for t in recent_ticks[-20:])
        vwap = total_value / total_volume if total_volume > 0 else current_tick.price
        
        return {
            'trade_intensity': trade_intensity,
            'price_momentum': price_momentum,
            'vwap': vwap,
            'volume_rate': total_volume / len(recent_ticks[-20:]) if recent_ticks else 0.0
        }
    
    def _calculate_microstructure_metrics(self, symbol: str, level2: Level2Data) -> MarketMicrostructure:
        """Calculate market microstructure metrics."""
        microstructure = MarketMicrostructure(symbol=symbol, timestamp=level2.timestamp)
        
        if not level2.best_bid or not level2.best_ask:
            return microstructure
        
        bid_price, bid_size = level2.best_bid
        ask_price, ask_size = level2.best_ask
        
        # Spread metrics
        spread = ask_price - bid_price
        mid_price = (bid_price + ask_price) / 2
        
        microstructure.bid_ask_spread = spread
        microstructure.relative_spread = spread / mid_price if mid_price > 0 else 0.0
        
        # Depth metrics
        microstructure.bid_depth = sum(size for _, size in level2.bids[:5])  # Top 5 levels
        microstructure.ask_depth = sum(size for _, size in level2.asks[:5])  # Top 5 levels
        microstructure.total_depth = microstructure.bid_depth + microstructure.ask_depth
        
        # Order flow imbalance
        if microstructure.total_depth > 0:
            microstructure.order_flow_imbalance = (microstructure.bid_depth - microstructure.ask_depth) / microstructure.total_depth
        
        return microstructure


class HFTMarketDataEngine:
    """High-frequency trading market data engine."""
    
    def __init__(self, max_symbols: int = 100):
        self.max_symbols = max_symbols
        self.processor = MarketDataProcessor()
        self.subscribers: Dict[str, List[Callable]] = defaultdict(list)
        self.is_running = False
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Performance metrics
        self.processing_times: Deque[float] = deque(maxlen=10000)
        self.tick_count = 0
        self.start_time = time.time()
        
    def subscribe_to_ticks(self, symbol: str, callback: Callable[[TickData, Dict[str, Any]], None]):
        """Subscribe to tick data for a symbol."""
        self.subscribers[f"tick_{symbol}"].append(callback)
        logger.info(f"Subscribed to tick data for {symbol}")
    
    def subscribe_to_level2(self, symbol: str, callback: Callable[[Level2Data, Dict[str, Any]], None]):
        """Subscribe to Level 2 data for a symbol."""
        self.subscribers[f"level2_{symbol}"].append(callback)
        logger.info(f"Subscribed to Level 2 data for {symbol}")
    
    async def process_tick_async(self, tick: TickData):
        """Process tick data asynchronously."""
        start_time = time.perf_counter()
        
        try:
            # Process tick
            result = self.processor.process_tick(tick)
            
            # Notify subscribers
            subscribers = self.subscribers.get(f"tick_{tick.symbol}", [])
            for callback in subscribers:
                try:
                    callback(tick, result['metrics'])
                except Exception as e:
                    logger.error(f"Error in tick callback: {e}")
            
            # Update performance metrics
            processing_time = (time.perf_counter() - start_time) * 1000  # milliseconds
            self.processing_times.append(processing_time)
            self.tick_count += 1
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing tick: {e}")
            return None
    
    async def process_level2_async(self, level2: Level2Data):
        """Process Level 2 data asynchronously."""
        start_time = time.perf_counter()
        
        try:
            # Process Level 2 data
            result = self.processor.process_level2(level2)
            
            # Notify subscribers
            subscribers = self.subscribers.get(f"level2_{level2.symbol}", [])
            for callback in subscribers:
                try:
                    callback(level2, result['microstructure'])
                except Exception as e:
                    logger.error(f"Error in Level 2 callback: {e}")
            
            # Update performance metrics
            processing_time = (time.perf_counter() - start_time) * 1000  # milliseconds
            self.processing_times.append(processing_time)
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing Level 2 data: {e}")
            return None
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        if not self.processing_times:
            return {'error': 'No processing times recorded'}
        
        processing_times = list(self.processing_times)
        uptime = time.time() - self.start_time
        
        return {
            'tick_count': self.tick_count,
            'uptime_seconds': uptime,
            'ticks_per_second': self.tick_count / uptime if uptime > 0 else 0,
            'avg_processing_time_ms': np.mean(processing_times),
            'min_processing_time_ms': np.min(processing_times),
            'max_processing_time_ms': np.max(processing_times),
            'p95_processing_time_ms': np.percentile(processing_times, 95),
            'p99_processing_time_ms': np.percentile(processing_times, 99),
            'active_symbols': len(self.processor.tick_buffers),
            'buffer_sizes': {symbol: len(buffer.buffer) for symbol, buffer in self.processor.tick_buffers.items()}
        }
    
    def get_market_snapshot(self, symbol: str) -> Dict[str, Any]:
        """Get current market snapshot for symbol."""
        snapshot = {
            'symbol': symbol,
            'timestamp': time.time()
        }
        
        # Level 2 data
        if symbol in self.processor.level2_data:
            level2 = self.processor.level2_data[symbol]
            snapshot['level2'] = {
                'best_bid': level2.best_bid,
                'best_ask': level2.best_ask,
                'spread': level2.spread,
                'mid_price': level2.mid_price
            }
        
        # Microstructure metrics
        if symbol in self.processor.microstructure_metrics:
            microstructure = self.processor.microstructure_metrics[symbol]
            snapshot['microstructure'] = {
                'bid_ask_spread': microstructure.bid_ask_spread,
                'relative_spread': microstructure.relative_spread,
                'order_flow_imbalance': microstructure.order_flow_imbalance,
                'total_depth': microstructure.total_depth
            }
        
        # Recent tick metrics
        if symbol in self.processor.tick_buffers:
            recent_ticks = self.processor.tick_buffers[symbol].get_recent_ticks(10)
            if recent_ticks:
                snapshot['recent_activity'] = {
                    'last_price': recent_ticks[-1].price,
                    'last_size': recent_ticks[-1].size,
                    'tick_count': len(recent_ticks),
                    'price_range': {
                        'high': max(t.price for t in recent_ticks),
                        'low': min(t.price for t in recent_ticks)
                    }
                }
        
        return snapshot
    
    def start(self):
        """Start the HFT market data engine."""
        self.is_running = True
        self.start_time = time.time()
        logger.info("HFT Market Data Engine started")
    
    def stop(self):
        """Stop the HFT market data engine."""
        self.is_running = False
        self.executor.shutdown(wait=True)
        logger.info("HFT Market Data Engine stopped")


# Global instance
hft_market_data_engine = HFTMarketDataEngine()
