"""
High-Frequency Trading Execution Engine.
Ultra-low latency order execution with advanced algorithms.
"""
import asyncio
import time
import uuid
import numpy as np
from typing import Dict, List, Tuple, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from collections import deque, defaultdict
import threading
from concurrent.futures import ThreadPoolExecutor
import warnings
warnings.filterwarnings('ignore')

from .order_book import Order, OrderSide, OrderType, order_book_engine
from .market_data import TickData, hft_market_data_engine

import structlog
logger = structlog.get_logger(__name__)


class ExecutionAlgorithm(Enum):
    """Execution algorithm types."""
    TWAP = "twap"  # Time-Weighted Average Price
    VWAP = "vwap"  # Volume-Weighted Average Price
    POV = "pov"    # Percentage of Volume
    ICEBERG = "iceberg"
    SNIPER = "sniper"
    MARKET_MAKING = "market_making"


class OrderStatus(Enum):
    """Order status enumeration."""
    PENDING = "pending"
    SUBMITTED = "submitted"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class ExecutionOrder:
    """Execution order with algorithm parameters."""
    order_id: str
    symbol: str
    side: OrderSide
    total_size: float
    algorithm: ExecutionAlgorithm
    
    # Algorithm parameters
    time_horizon: Optional[int] = None  # seconds
    participation_rate: Optional[float] = None  # for POV
    slice_size: Optional[float] = None  # for Iceberg
    price_limit: Optional[float] = None
    
    # Execution state
    filled_size: float = 0.0
    avg_fill_price: float = 0.0
    status: OrderStatus = OrderStatus.PENDING
    child_orders: List[str] = field(default_factory=list)
    start_time: float = field(default_factory=time.time)
    
    @property
    def remaining_size(self) -> float:
        """Get remaining size to execute."""
        return self.total_size - self.filled_size
    
    @property
    def fill_rate(self) -> float:
        """Get fill rate (0.0 to 1.0)."""
        return self.filled_size / self.total_size if self.total_size > 0 else 0.0
    
    @property
    def elapsed_time(self) -> float:
        """Get elapsed execution time in seconds."""
        return time.time() - self.start_time


class TWAPExecutor:
    """Time-Weighted Average Price execution algorithm."""
    
    def __init__(self, execution_order: ExecutionOrder):
        self.execution_order = execution_order
        self.slice_interval = 30  # seconds between slices
        self.last_slice_time = 0.0
        
    def get_next_slice_size(self) -> float:
        """Calculate next slice size."""
        remaining_time = max(1, self.execution_order.time_horizon - self.execution_order.elapsed_time)
        remaining_size = self.execution_order.remaining_size
        
        # Simple TWAP: divide remaining size by remaining time intervals
        intervals_left = max(1, remaining_time / self.slice_interval)
        slice_size = remaining_size / intervals_left
        
        return min(slice_size, remaining_size)
    
    def should_send_slice(self) -> bool:
        """Check if it's time to send next slice."""
        return time.time() - self.last_slice_time >= self.slice_interval
    
    def execute_slice(self) -> Optional[Order]:
        """Execute next TWAP slice."""
        if not self.should_send_slice():
            return None
        
        slice_size = self.get_next_slice_size()
        if slice_size <= 0:
            return None
        
        # Create child order
        order = Order(
            order_id=f"{self.execution_order.order_id}_slice_{len(self.execution_order.child_orders)}",
            symbol=self.execution_order.symbol,
            side=self.execution_order.side,
            price=self.execution_order.price_limit or 0.0,  # Market order if no limit
            size=slice_size,
            timestamp=time.time(),
            order_type=OrderType.LIMIT if self.execution_order.price_limit else OrderType.MARKET
        )
        
        self.last_slice_time = time.time()
        self.execution_order.child_orders.append(order.order_id)
        
        return order


class VWAPExecutor:
    """Volume-Weighted Average Price execution algorithm."""
    
    def __init__(self, execution_order: ExecutionOrder):
        self.execution_order = execution_order
        self.volume_history: deque = deque(maxlen=100)
        self.target_participation = 0.1  # 10% of volume
        
    def update_volume_data(self, volume: float):
        """Update volume history."""
        self.volume_history.append(volume)
    
    def get_expected_volume(self) -> float:
        """Get expected volume for next period."""
        if not self.volume_history:
            return 1000.0  # Default volume
        
        # Simple moving average of recent volume
        return np.mean(list(self.volume_history))
    
    def get_next_slice_size(self) -> float:
        """Calculate next slice size based on volume."""
        expected_volume = self.get_expected_volume()
        target_size = expected_volume * self.target_participation
        
        return min(target_size, self.execution_order.remaining_size)
    
    def execute_slice(self) -> Optional[Order]:
        """Execute next VWAP slice."""
        slice_size = self.get_next_slice_size()
        if slice_size <= 0:
            return None
        
        order = Order(
            order_id=f"{self.execution_order.order_id}_vwap_{len(self.execution_order.child_orders)}",
            symbol=self.execution_order.symbol,
            side=self.execution_order.side,
            price=self.execution_order.price_limit or 0.0,
            size=slice_size,
            timestamp=time.time(),
            order_type=OrderType.LIMIT if self.execution_order.price_limit else OrderType.MARKET
        )
        
        self.execution_order.child_orders.append(order.order_id)
        return order


class IcebergExecutor:
    """Iceberg order execution algorithm."""
    
    def __init__(self, execution_order: ExecutionOrder):
        self.execution_order = execution_order
        self.visible_size = execution_order.slice_size or (execution_order.total_size * 0.1)
        self.current_visible_order: Optional[str] = None
        
    def execute_slice(self) -> Optional[Order]:
        """Execute next iceberg slice."""
        if self.current_visible_order:
            # Wait for current slice to be filled
            return None
        
        slice_size = min(self.visible_size, self.execution_order.remaining_size)
        if slice_size <= 0:
            return None
        
        order = Order(
            order_id=f"{self.execution_order.order_id}_iceberg_{len(self.execution_order.child_orders)}",
            symbol=self.execution_order.symbol,
            side=self.execution_order.side,
            price=self.execution_order.price_limit or 0.0,
            size=slice_size,
            timestamp=time.time(),
            order_type=OrderType.LIMIT if self.execution_order.price_limit else OrderType.MARKET
        )
        
        self.current_visible_order = order.order_id
        self.execution_order.child_orders.append(order.order_id)
        
        return order
    
    def on_order_filled(self, order_id: str):
        """Handle order fill notification."""
        if order_id == self.current_visible_order:
            self.current_visible_order = None


class SniperExecutor:
    """Sniper execution algorithm for opportunistic fills."""
    
    def __init__(self, execution_order: ExecutionOrder):
        self.execution_order = execution_order
        self.price_threshold = 0.001  # 0.1% price improvement threshold
        self.last_market_price = None
        
    def should_snipe(self, current_price: float) -> bool:
        """Check if current price presents sniping opportunity."""
        if not self.last_market_price:
            self.last_market_price = current_price
            return False
        
        if self.execution_order.side == OrderSide.BUY:
            # Buy when price drops
            price_change = (self.last_market_price - current_price) / self.last_market_price
            return price_change >= self.price_threshold
        else:
            # Sell when price rises
            price_change = (current_price - self.last_market_price) / self.last_market_price
            return price_change >= self.price_threshold
    
    def execute_slice(self, current_price: float) -> Optional[Order]:
        """Execute sniper order if conditions are met."""
        if not self.should_snipe(current_price):
            return None
        
        # Aggressive size for sniping
        slice_size = min(self.execution_order.remaining_size * 0.5, self.execution_order.remaining_size)
        
        order = Order(
            order_id=f"{self.execution_order.order_id}_snipe_{len(self.execution_order.child_orders)}",
            symbol=self.execution_order.symbol,
            side=self.execution_order.side,
            price=current_price,  # Market price
            size=slice_size,
            timestamp=time.time(),
            order_type=OrderType.MARKET
        )
        
        self.execution_order.child_orders.append(order.order_id)
        self.last_market_price = current_price
        
        return order


class MarketMaker:
    """Market making algorithm."""
    
    def __init__(self, symbol: str, spread_target: float = 0.001):
        self.symbol = symbol
        self.spread_target = spread_target
        self.position = 0.0
        self.max_position = 1000.0
        self.active_orders: Dict[str, Order] = {}
        
    def get_quotes(self, mid_price: float) -> Tuple[Optional[Order], Optional[Order]]:
        """Generate bid and ask quotes."""
        half_spread = self.spread_target / 2
        
        bid_price = mid_price - half_spread
        ask_price = mid_price + half_spread
        
        # Adjust for inventory
        inventory_skew = self.position / self.max_position * 0.0005  # 0.05% skew per 100% inventory
        bid_price -= inventory_skew
        ask_price -= inventory_skew
        
        bid_order = None
        ask_order = None
        
        # Only quote if within position limits
        if abs(self.position - 100) < self.max_position:  # Can buy more
            bid_order = Order(
                order_id=f"mm_bid_{uuid.uuid4().hex[:8]}",
                symbol=self.symbol,
                side=OrderSide.BUY,
                price=bid_price,
                size=100.0,
                timestamp=time.time(),
                order_type=OrderType.LIMIT
            )
        
        if abs(self.position + 100) < self.max_position:  # Can sell more
            ask_order = Order(
                order_id=f"mm_ask_{uuid.uuid4().hex[:8]}",
                symbol=self.symbol,
                side=OrderSide.SELL,
                price=ask_price,
                size=100.0,
                timestamp=time.time(),
                order_type=OrderType.LIMIT
            )
        
        return bid_order, ask_order
    
    def update_position(self, trade_size: float, side: OrderSide):
        """Update position from trade."""
        if side == OrderSide.BUY:
            self.position += trade_size
        else:
            self.position -= trade_size


class HFTExecutionEngine:
    """High-frequency trading execution engine."""
    
    def __init__(self):
        self.execution_orders: Dict[str, ExecutionOrder] = {}
        self.executors: Dict[str, Any] = {}
        self.market_makers: Dict[str, MarketMaker] = {}
        
        self.executor_pool = ThreadPoolExecutor(max_workers=8)
        self.is_running = False
        
        # Performance tracking
        self.execution_times: deque = deque(maxlen=10000)
        self.fill_rates: Dict[str, float] = {}
        
    def submit_execution_order(self, execution_order: ExecutionOrder) -> str:
        """Submit execution order."""
        order_id = execution_order.order_id
        self.execution_orders[order_id] = execution_order
        
        # Create appropriate executor
        if execution_order.algorithm == ExecutionAlgorithm.TWAP:
            self.executors[order_id] = TWAPExecutor(execution_order)
        elif execution_order.algorithm == ExecutionAlgorithm.VWAP:
            self.executors[order_id] = VWAPExecutor(execution_order)
        elif execution_order.algorithm == ExecutionAlgorithm.ICEBERG:
            self.executors[order_id] = IcebergExecutor(execution_order)
        elif execution_order.algorithm == ExecutionAlgorithm.SNIPER:
            self.executors[order_id] = SniperExecutor(execution_order)
        
        execution_order.status = OrderStatus.SUBMITTED
        logger.info(f"Submitted execution order {order_id} with algorithm {execution_order.algorithm.value}")
        
        return order_id
    
    def cancel_execution_order(self, order_id: str) -> bool:
        """Cancel execution order."""
        if order_id in self.execution_orders:
            execution_order = self.execution_orders[order_id]
            execution_order.status = OrderStatus.CANCELLED
            
            # Cancel all child orders
            for child_id in execution_order.child_orders:
                order_book_engine.remove_order(execution_order.symbol, child_id)
            
            # Clean up
            self.executors.pop(order_id, None)
            
            logger.info(f"Cancelled execution order {order_id}")
            return True
        
        return False
    
    def start_market_making(self, symbol: str, spread_target: float = 0.001):
        """Start market making for symbol."""
        self.market_makers[symbol] = MarketMaker(symbol, spread_target)
        logger.info(f"Started market making for {symbol}")
    
    def stop_market_making(self, symbol: str):
        """Stop market making for symbol."""
        if symbol in self.market_makers:
            del self.market_makers[symbol]
            logger.info(f"Stopped market making for {symbol}")
    
    async def execution_loop(self):
        """Main execution loop."""
        while self.is_running:
            try:
                # Process execution orders
                for order_id, execution_order in list(self.execution_orders.items()):
                    if execution_order.status not in [OrderStatus.SUBMITTED, OrderStatus.PARTIALLY_FILLED]:
                        continue
                    
                    executor = self.executors.get(order_id)
                    if not executor:
                        continue
                    
                    # Execute slice based on algorithm
                    child_order = None
                    if isinstance(executor, (TWAPExecutor, VWAPExecutor, IcebergExecutor)):
                        child_order = executor.execute_slice()
                    elif isinstance(executor, SniperExecutor):
                        # Get current market price
                        snapshot = hft_market_data_engine.get_market_snapshot(execution_order.symbol)
                        if snapshot and 'level2' in snapshot and snapshot['level2']['mid_price']:
                            child_order = executor.execute_slice(snapshot['level2']['mid_price'])
                    
                    # Submit child order
                    if child_order:
                        order_book_engine.add_order(execution_order.symbol, child_order)
                        logger.debug(f"Submitted child order {child_order.order_id} for {order_id}")
                
                # Process market making
                for symbol, market_maker in self.market_makers.items():
                    snapshot = hft_market_data_engine.get_market_snapshot(symbol)
                    if snapshot and 'level2' in snapshot and snapshot['level2']['mid_price']:
                        mid_price = snapshot['level2']['mid_price']
                        bid_order, ask_order = market_maker.get_quotes(mid_price)
                        
                        if bid_order:
                            order_book_engine.add_order(symbol, bid_order)
                        if ask_order:
                            order_book_engine.add_order(symbol, ask_order)
                
                await asyncio.sleep(0.001)  # 1ms loop
                
            except Exception as e:
                logger.error(f"Error in execution loop: {e}")
                await asyncio.sleep(0.01)
    
    def get_execution_status(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Get execution order status."""
        if order_id not in self.execution_orders:
            return None
        
        execution_order = self.execution_orders[order_id]
        
        return {
            'order_id': order_id,
            'symbol': execution_order.symbol,
            'algorithm': execution_order.algorithm.value,
            'total_size': execution_order.total_size,
            'filled_size': execution_order.filled_size,
            'remaining_size': execution_order.remaining_size,
            'fill_rate': execution_order.fill_rate,
            'avg_fill_price': execution_order.avg_fill_price,
            'status': execution_order.status.value,
            'elapsed_time': execution_order.elapsed_time,
            'child_orders': len(execution_order.child_orders)
        }
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get execution performance metrics."""
        active_orders = len([o for o in self.execution_orders.values() 
                           if o.status in [OrderStatus.SUBMITTED, OrderStatus.PARTIALLY_FILLED]])
        
        completed_orders = [o for o in self.execution_orders.values() 
                          if o.status == OrderStatus.FILLED]
        
        avg_fill_time = 0.0
        if completed_orders:
            fill_times = [o.elapsed_time for o in completed_orders]
            avg_fill_time = np.mean(fill_times)
        
        return {
            'total_orders': len(self.execution_orders),
            'active_orders': active_orders,
            'completed_orders': len(completed_orders),
            'avg_fill_time': avg_fill_time,
            'market_makers_active': len(self.market_makers),
            'execution_algorithms': list(set(o.algorithm.value for o in self.execution_orders.values()))
        }
    
    def start(self):
        """Start execution engine."""
        self.is_running = True
        logger.info("HFT Execution Engine started")
    
    def stop(self):
        """Stop execution engine."""
        self.is_running = False
        self.executor_pool.shutdown(wait=True)
        logger.info("HFT Execution Engine stopped")


# Global instance
hft_execution_engine = HFTExecutionEngine()
