"""
Advanced Order Book Engine for High-Frequency Trading.
Real-time order book reconstruction and analysis.
"""
import time
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, NamedTuple
from collections import defaultdict, OrderedDict
from dataclasses import dataclass, field
from enum import Enum
import bisect
import threading
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


class OrderSide(Enum):
    """Order side enumeration."""
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    """Order type enumeration."""
    LIMIT = "limit"
    MARKET = "market"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


@dataclass
class Order:
    """Individual order in the order book."""
    order_id: str
    symbol: str
    side: OrderSide
    price: float
    size: float
    timestamp: float
    order_type: OrderType = OrderType.LIMIT
    filled_size: float = 0.0
    
    @property
    def remaining_size(self) -> float:
        """Get remaining unfilled size."""
        return self.size - self.filled_size
    
    @property
    def is_filled(self) -> bool:
        """Check if order is completely filled."""
        return self.filled_size >= self.size
    
    def fill(self, size: float) -> float:
        """Fill order with given size, return actual filled amount."""
        fillable = min(size, self.remaining_size)
        self.filled_size += fillable
        return fillable


class PriceLevel:
    """Price level in the order book."""
    
    def __init__(self, price: float):
        self.price = price
        self.orders: OrderedDict[str, Order] = OrderedDict()
        self.total_size = 0.0
        self.order_count = 0
        
    def add_order(self, order: Order):
        """Add order to this price level."""
        if order.order_id in self.orders:
            # Update existing order
            old_size = self.orders[order.order_id].remaining_size
            self.orders[order.order_id] = order
            self.total_size += order.remaining_size - old_size
        else:
            # New order
            self.orders[order.order_id] = order
            self.total_size += order.remaining_size
            self.order_count += 1
    
    def remove_order(self, order_id: str) -> Optional[Order]:
        """Remove order from this price level."""
        if order_id in self.orders:
            order = self.orders.pop(order_id)
            self.total_size -= order.remaining_size
            self.order_count -= 1
            return order
        return None
    
    def fill_orders(self, size: float) -> List[Tuple[Order, float]]:
        """Fill orders at this level with given size (FIFO)."""
        fills = []
        remaining_size = size
        
        orders_to_remove = []
        for order_id, order in self.orders.items():
            if remaining_size <= 0:
                break
                
            filled_amount = order.fill(remaining_size)
            fills.append((order, filled_amount))
            remaining_size -= filled_amount
            self.total_size -= filled_amount
            
            if order.is_filled:
                orders_to_remove.append(order_id)
        
        # Remove filled orders
        for order_id in orders_to_remove:
            self.orders.pop(order_id)
            self.order_count -= 1
        
        return fills
    
    def is_empty(self) -> bool:
        """Check if price level is empty."""
        return self.order_count == 0


class OrderBook:
    """Real-time order book with advanced analytics."""
    
    def __init__(self, symbol: str):
        self.symbol = symbol
        self.bids: Dict[float, PriceLevel] = {}  # price -> PriceLevel
        self.asks: Dict[float, PriceLevel] = {}  # price -> PriceLevel
        self.orders: Dict[str, Order] = {}  # order_id -> Order
        
        # Sorted price lists for fast access
        self.bid_prices: List[float] = []  # Descending order
        self.ask_prices: List[float] = []  # Ascending order
        
        self.last_update = time.time()
        self.sequence_number = 0
        self.lock = threading.RLock()
        
        # Analytics
        self.trade_history: List[Dict[str, Any]] = []
        self.depth_history: List[Dict[str, Any]] = []
        
    def add_order(self, order: Order):
        """Add order to the order book."""
        with self.lock:
            self.orders[order.order_id] = order
            
            if order.side == OrderSide.BUY:
                self._add_bid_order(order)
            else:
                self._add_ask_order(order)
            
            self.last_update = time.time()
            self.sequence_number += 1
    
    def _add_bid_order(self, order: Order):
        """Add bid order to the book."""
        price = order.price
        
        if price not in self.bids:
            self.bids[price] = PriceLevel(price)
            # Insert price in descending order
            bisect.insort(self.bid_prices, price)
            self.bid_prices.reverse()  # Keep descending
            self.bid_prices = sorted(set(self.bid_prices), reverse=True)
        
        self.bids[price].add_order(order)
    
    def _add_ask_order(self, order: Order):
        """Add ask order to the book."""
        price = order.price
        
        if price not in self.asks:
            self.asks[price] = PriceLevel(price)
            # Insert price in ascending order
            bisect.insort(self.ask_prices, price)
            self.ask_prices = sorted(set(self.ask_prices))
        
        self.asks[price].add_order(order)
    
    def remove_order(self, order_id: str) -> Optional[Order]:
        """Remove order from the order book."""
        with self.lock:
            if order_id not in self.orders:
                return None
            
            order = self.orders.pop(order_id)
            
            if order.side == OrderSide.BUY:
                level = self.bids.get(order.price)
                if level:
                    level.remove_order(order_id)
                    if level.is_empty():
                        del self.bids[order.price]
                        self.bid_prices.remove(order.price)
            else:
                level = self.asks.get(order.price)
                if level:
                    level.remove_order(order_id)
                    if level.is_empty():
                        del self.asks[order.price]
                        self.ask_prices.remove(order.price)
            
            self.last_update = time.time()
            self.sequence_number += 1
            return order
    
    def execute_market_order(self, side: OrderSide, size: float) -> List[Dict[str, Any]]:
        """Execute market order against the book."""
        with self.lock:
            trades = []
            remaining_size = size
            
            if side == OrderSide.BUY:
                # Buy market order - match against asks
                prices_to_check = self.ask_prices.copy()
                for price in prices_to_check:
                    if remaining_size <= 0:
                        break
                    
                    level = self.asks.get(price)
                    if not level:
                        continue
                    
                    fills = level.fill_orders(remaining_size)
                    for order, filled_size in fills:
                        trades.append({
                            'price': price,
                            'size': filled_size,
                            'side': 'buy',
                            'timestamp': time.time(),
                            'order_id': order.order_id
                        })
                        remaining_size -= filled_size
                    
                    if level.is_empty():
                        del self.asks[price]
                        self.ask_prices.remove(price)
            
            else:
                # Sell market order - match against bids
                prices_to_check = self.bid_prices.copy()
                for price in prices_to_check:
                    if remaining_size <= 0:
                        break
                    
                    level = self.bids.get(price)
                    if not level:
                        continue
                    
                    fills = level.fill_orders(remaining_size)
                    for order, filled_size in fills:
                        trades.append({
                            'price': price,
                            'size': filled_size,
                            'side': 'sell',
                            'timestamp': time.time(),
                            'order_id': order.order_id
                        })
                        remaining_size -= filled_size
                    
                    if level.is_empty():
                        del self.bids[price]
                        self.bid_prices.remove(price)
            
            # Record trades
            self.trade_history.extend(trades)
            self.last_update = time.time()
            self.sequence_number += 1
            
            return trades
    
    @property
    def best_bid(self) -> Optional[Tuple[float, float]]:
        """Get best bid (price, size)."""
        if not self.bid_prices:
            return None
        price = self.bid_prices[0]
        level = self.bids.get(price)
        return (price, level.total_size) if level else None
    
    @property
    def best_ask(self) -> Optional[Tuple[float, float]]:
        """Get best ask (price, size)."""
        if not self.ask_prices:
            return None
        price = self.ask_prices[0]
        level = self.asks.get(price)
        return (price, level.total_size) if level else None
    
    @property
    def spread(self) -> Optional[float]:
        """Get bid-ask spread."""
        bid = self.best_bid
        ask = self.best_ask
        if bid and ask:
            return ask[0] - bid[0]
        return None
    
    @property
    def mid_price(self) -> Optional[float]:
        """Get mid price."""
        bid = self.best_bid
        ask = self.best_ask
        if bid and ask:
            return (bid[0] + ask[0]) / 2
        return None
    
    def get_depth(self, levels: int = 10) -> Dict[str, List[Tuple[float, float]]]:
        """Get order book depth."""
        with self.lock:
            bids = []
            asks = []
            
            # Get top bid levels
            for i, price in enumerate(self.bid_prices[:levels]):
                level = self.bids.get(price)
                if level:
                    bids.append((price, level.total_size))
            
            # Get top ask levels
            for i, price in enumerate(self.ask_prices[:levels]):
                level = self.asks.get(price)
                if level:
                    asks.append((price, level.total_size))
            
            return {'bids': bids, 'asks': asks}
    
    def calculate_vwap(self, side: OrderSide, size: float) -> Optional[float]:
        """Calculate VWAP for given size."""
        with self.lock:
            total_value = 0.0
            total_size = 0.0
            remaining_size = size
            
            if side == OrderSide.BUY:
                # Calculate VWAP against asks
                for price in self.ask_prices:
                    if remaining_size <= 0:
                        break
                    
                    level = self.asks.get(price)
                    if not level:
                        continue
                    
                    available_size = min(level.total_size, remaining_size)
                    total_value += price * available_size
                    total_size += available_size
                    remaining_size -= available_size
            
            else:
                # Calculate VWAP against bids
                for price in self.bid_prices:
                    if remaining_size <= 0:
                        break
                    
                    level = self.bids.get(price)
                    if not level:
                        continue
                    
                    available_size = min(level.total_size, remaining_size)
                    total_value += price * available_size
                    total_size += available_size
                    remaining_size -= available_size
            
            return total_value / total_size if total_size > 0 else None
    
    def get_market_impact(self, side: OrderSide, size: float) -> Dict[str, float]:
        """Calculate market impact for given order size."""
        current_mid = self.mid_price
        if not current_mid:
            return {'impact': 0.0, 'vwap': 0.0}
        
        vwap = self.calculate_vwap(side, size)
        if not vwap:
            return {'impact': 0.0, 'vwap': 0.0}
        
        # Impact as percentage difference from mid price
        impact = abs(vwap - current_mid) / current_mid
        
        return {
            'impact': impact,
            'vwap': vwap,
            'mid_price': current_mid,
            'impact_bps': impact * 10000  # basis points
        }
    
    def get_order_book_imbalance(self) -> float:
        """Calculate order book imbalance."""
        bid = self.best_bid
        ask = self.best_ask
        
        if not bid or not ask:
            return 0.0
        
        bid_size = bid[1]
        ask_size = ask[1]
        total_size = bid_size + ask_size
        
        if total_size == 0:
            return 0.0
        
        return (bid_size - ask_size) / total_size
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get order book statistics."""
        with self.lock:
            depth = self.get_depth(5)
            
            stats = {
                'symbol': self.symbol,
                'timestamp': self.last_update,
                'sequence': self.sequence_number,
                'best_bid': self.best_bid,
                'best_ask': self.best_ask,
                'spread': self.spread,
                'mid_price': self.mid_price,
                'imbalance': self.get_order_book_imbalance(),
                'total_orders': len(self.orders),
                'bid_levels': len(self.bids),
                'ask_levels': len(self.asks),
                'depth': depth,
                'recent_trades': len(self.trade_history[-100:])
            }
            
            # Calculate depth metrics
            if depth['bids']:
                stats['bid_depth_5'] = sum(size for _, size in depth['bids'])
            if depth['asks']:
                stats['ask_depth_5'] = sum(size for _, size in depth['asks'])
            
            return stats


class OrderBookEngine:
    """Engine managing multiple order books."""
    
    def __init__(self):
        self.order_books: Dict[str, OrderBook] = {}
        self.lock = threading.RLock()
        
    def get_or_create_book(self, symbol: str) -> OrderBook:
        """Get or create order book for symbol."""
        with self.lock:
            if symbol not in self.order_books:
                self.order_books[symbol] = OrderBook(symbol)
                logger.info(f"Created order book for {symbol}")
            return self.order_books[symbol]
    
    def add_order(self, symbol: str, order: Order):
        """Add order to order book."""
        book = self.get_or_create_book(symbol)
        book.add_order(order)
    
    def remove_order(self, symbol: str, order_id: str) -> Optional[Order]:
        """Remove order from order book."""
        if symbol in self.order_books:
            return self.order_books[symbol].remove_order(order_id)
        return None
    
    def execute_market_order(self, symbol: str, side: OrderSide, size: float) -> List[Dict[str, Any]]:
        """Execute market order."""
        book = self.get_or_create_book(symbol)
        return book.execute_market_order(side, size)
    
    def get_book_snapshot(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get order book snapshot."""
        if symbol in self.order_books:
            return self.order_books[symbol].get_statistics()
        return None
    
    def get_all_snapshots(self) -> Dict[str, Dict[str, Any]]:
        """Get snapshots of all order books."""
        with self.lock:
            return {symbol: book.get_statistics() for symbol, book in self.order_books.items()}
    
    def calculate_cross_book_metrics(self) -> Dict[str, Any]:
        """Calculate metrics across all order books."""
        with self.lock:
            if not self.order_books:
                return {}
            
            spreads = []
            imbalances = []
            total_orders = 0
            
            for book in self.order_books.values():
                if book.spread is not None:
                    spreads.append(book.spread)
                imbalances.append(book.get_order_book_imbalance())
                total_orders += len(book.orders)
            
            return {
                'total_symbols': len(self.order_books),
                'total_orders': total_orders,
                'avg_spread': np.mean(spreads) if spreads else 0.0,
                'avg_imbalance': np.mean(imbalances) if imbalances else 0.0,
                'spread_std': np.std(spreads) if spreads else 0.0,
                'active_books': len([book for book in self.order_books.values() if len(book.orders) > 0])
            }


# Global instance
order_book_engine = OrderBookEngine()
