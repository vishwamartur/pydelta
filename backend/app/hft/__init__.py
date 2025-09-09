"""
High-Frequency Trading (HFT) Engine Package.
Sub-millisecond latency trading with advanced order book modeling.
"""

__version__ = "1.0.0"
__author__ = "HFT Trading Engine"

# HFT Engine Components
from .market_data import HFTMarketDataEngine
from .order_book import OrderBookEngine
from .execution import HFTExecutionEngine
from .strategies import HFTStrategyEngine
from .latency import LatencyOptimizer

__all__ = [
    "HFTMarketDataEngine",
    "OrderBookEngine", 
    "HFTExecutionEngine",
    "HFTStrategyEngine",
    "LatencyOptimizer"
]
