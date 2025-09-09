"""
Advanced Order Management System (OMS) Package.
Sophisticated order routing, execution algorithms, and portfolio management.
"""

__version__ = "1.0.0"
__author__ = "Advanced OMS Engine"

# OMS Core Components
from .order_router import SmartOrderRouter
from .execution_algorithms import ExecutionAlgorithmEngine
from .market_impact import MarketImpactModel
from .portfolio_manager import AdvancedPortfolioManager

__all__ = [
    "SmartOrderRouter",
    "ExecutionAlgorithmEngine",
    "MarketImpactModel",
    "AdvancedPortfolioManager"
]
