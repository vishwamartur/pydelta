"""
DeFi Integration & Yield Optimization Package.
Automated Market Maker integration, liquidity pool analytics, and yield farming.
"""

__version__ = "1.0.0"
__author__ = "DeFi Trading Engine"

# DeFi Engine Components
from .protocols import DeFiProtocolManager
from .amm import AMMEngine
from .liquidity import LiquidityPoolAnalyzer
from .yield_farming import YieldFarmingOptimizer
from .arbitrage import CrossChainArbitrage
from .risk_assessment import DeFiRiskAssessment

__all__ = [
    "DeFiProtocolManager",
    "AMMEngine",
    "LiquidityPoolAnalyzer", 
    "YieldFarmingOptimizer",
    "CrossChainArbitrage",
    "DeFiRiskAssessment"
]
