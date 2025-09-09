"""
Cross-Chain Arbitrage Detection and Execution.
Advanced arbitrage opportunities across different blockchain networks.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict
import time
import math
import warnings
warnings.filterwarnings('ignore')

from .protocols import ChainType
from .amm import LiquidityPool, SwapQuote

import structlog
logger = structlog.get_logger(__name__)


class ArbitrageType(Enum):
    """Types of arbitrage opportunities."""
    CROSS_CHAIN = "cross_chain"  # Between different blockchains
    CROSS_DEX = "cross_dex"  # Between different DEXs on same chain
    TRIANGULAR = "triangular"  # Three-way arbitrage
    FLASH_LOAN = "flash_loan"  # Flash loan arbitrage
    YIELD_ARBITRAGE = "yield_arbitrage"  # Yield rate differences


@dataclass
class ArbitrageOpportunity:
    """Arbitrage opportunity representation."""
    opportunity_id: str
    arbitrage_type: ArbitrageType
    
    # Trading path
    source_chain: ChainType
    target_chain: ChainType
    source_protocol: str
    target_protocol: str
    
    # Asset information
    asset_symbol: str
    asset_address_source: str
    asset_address_target: str
    
    # Price information
    source_price: float
    target_price: float
    price_difference: float
    price_difference_percentage: float
    
    # Execution details
    optimal_trade_size: float
    estimated_profit: float
    estimated_profit_percentage: float
    
    # Costs and risks
    gas_cost_source: float
    gas_cost_target: float
    bridge_fee: float
    slippage_source: float
    slippage_target: float
    
    # Timing
    execution_time_estimate: float  # seconds
    opportunity_window: float  # seconds until opportunity expires
    
    # Risk assessment
    liquidity_risk: float
    bridge_risk: float
    execution_risk: float
    
    # Metadata
    discovered_at: float
    last_updated: float
    is_executable: bool = True
    
    @property
    def net_profit(self) -> float:
        """Calculate net profit after all costs."""
        total_costs = self.gas_cost_source + self.gas_cost_target + self.bridge_fee
        return self.estimated_profit - total_costs
    
    @property
    def net_profit_percentage(self) -> float:
        """Calculate net profit percentage."""
        if self.optimal_trade_size > 0:
            return (self.net_profit / self.optimal_trade_size) * 100
        return 0.0
    
    @property
    def risk_score(self) -> float:
        """Calculate overall risk score (0-100)."""
        return (self.liquidity_risk + self.bridge_risk + self.execution_risk) / 3


@dataclass
class BridgeInfo:
    """Cross-chain bridge information."""
    bridge_name: str
    source_chain: ChainType
    target_chain: ChainType
    
    # Supported assets
    supported_assets: List[str]
    
    # Costs and timing
    base_fee: float
    fee_percentage: float
    min_amount: float
    max_amount: float
    estimated_time_minutes: int
    
    # Risk metrics
    tvl_usd: float
    security_score: float  # 0-100
    uptime_percentage: float
    
    # Status
    is_active: bool = True
    last_updated: float = 0.0


class CrossChainPriceMonitor:
    """Monitor prices across different chains."""
    
    def __init__(self):
        self.price_feeds: Dict[str, Dict[ChainType, float]] = defaultdict(dict)
        self.last_update: Dict[str, float] = {}
        
    def update_price(self, asset: str, chain: ChainType, price: float):
        """Update price for asset on specific chain."""
        self.price_feeds[asset][chain] = price
        self.last_update[f"{asset}_{chain.value}"] = time.time()
        
    def get_price(self, asset: str, chain: ChainType) -> Optional[float]:
        """Get price for asset on specific chain."""
        return self.price_feeds.get(asset, {}).get(chain)
    
    def get_price_differences(self, asset: str) -> List[Tuple[ChainType, ChainType, float, float]]:
        """Get price differences for asset across chains."""
        if asset not in self.price_feeds:
            return []
        
        chain_prices = self.price_feeds[asset]
        differences = []
        
        chains = list(chain_prices.keys())
        for i, chain1 in enumerate(chains):
            for chain2 in chains[i+1:]:
                price1 = chain_prices[chain1]
                price2 = chain_prices[chain2]
                
                if price1 > 0 and price2 > 0:
                    diff = abs(price1 - price2)
                    diff_percentage = (diff / min(price1, price2)) * 100
                    differences.append((chain1, chain2, diff, diff_percentage))
        
        # Sort by percentage difference
        differences.sort(key=lambda x: x[3], reverse=True)
        return differences
    
    def get_all_arbitrage_pairs(self, min_difference_percentage: float = 1.0) -> List[Dict[str, Any]]:
        """Get all potential arbitrage pairs."""
        arbitrage_pairs = []
        
        for asset in self.price_feeds.keys():
            differences = self.get_price_differences(asset)
            
            for chain1, chain2, diff, diff_pct in differences:
                if diff_pct >= min_difference_percentage:
                    price1 = self.price_feeds[asset][chain1]
                    price2 = self.price_feeds[asset][chain2]
                    
                    # Determine buy/sell chains
                    if price1 < price2:
                        buy_chain, sell_chain = chain1, chain2
                        buy_price, sell_price = price1, price2
                    else:
                        buy_chain, sell_chain = chain2, chain1
                        buy_price, sell_price = price2, price1
                    
                    arbitrage_pairs.append({
                        'asset': asset,
                        'buy_chain': buy_chain,
                        'sell_chain': sell_chain,
                        'buy_price': buy_price,
                        'sell_price': sell_price,
                        'price_difference': diff,
                        'price_difference_percentage': diff_pct
                    })
        
        return arbitrage_pairs


class BridgeManager:
    """Manage cross-chain bridges."""
    
    def __init__(self):
        self.bridges: Dict[str, BridgeInfo] = {}
        self._initialize_bridges()
    
    def _initialize_bridges(self):
        """Initialize known bridges."""
        bridges_data = [
            {
                'name': 'Multichain',
                'pairs': [
                    (ChainType.ETHEREUM, ChainType.BSC),
                    (ChainType.ETHEREUM, ChainType.POLYGON),
                    (ChainType.BSC, ChainType.POLYGON)
                ],
                'assets': ['USDC', 'USDT', 'ETH', 'BTC'],
                'fee_pct': 0.1,
                'time_min': 10,
                'security': 85
            },
            {
                'name': 'Hop Protocol',
                'pairs': [
                    (ChainType.ETHEREUM, ChainType.POLYGON),
                    (ChainType.ETHEREUM, ChainType.ARBITRUM),
                    (ChainType.ETHEREUM, ChainType.OPTIMISM)
                ],
                'assets': ['USDC', 'USDT', 'ETH', 'DAI'],
                'fee_pct': 0.05,
                'time_min': 5,
                'security': 90
            },
            {
                'name': 'Stargate',
                'pairs': [
                    (ChainType.ETHEREUM, ChainType.BSC),
                    (ChainType.ETHEREUM, ChainType.AVALANCHE),
                    (ChainType.BSC, ChainType.AVALANCHE)
                ],
                'assets': ['USDC', 'USDT'],
                'fee_pct': 0.06,
                'time_min': 3,
                'security': 88
            }
        ]
        
        for bridge_data in bridges_data:
            for source_chain, target_chain in bridge_data['pairs']:
                bridge_id = f"{bridge_data['name']}_{source_chain.value}_{target_chain.value}"
                
                self.bridges[bridge_id] = BridgeInfo(
                    bridge_name=bridge_data['name'],
                    source_chain=source_chain,
                    target_chain=target_chain,
                    supported_assets=bridge_data['assets'],
                    base_fee=5.0,  # $5 base fee
                    fee_percentage=bridge_data['fee_pct'] / 100,
                    min_amount=10.0,
                    max_amount=1000000.0,
                    estimated_time_minutes=bridge_data['time_min'],
                    tvl_usd=100000000,  # Mock TVL
                    security_score=bridge_data['security'],
                    uptime_percentage=99.5,
                    last_updated=time.time()
                )
    
    def get_bridge(self, source_chain: ChainType, target_chain: ChainType, 
                  asset: str) -> Optional[BridgeInfo]:
        """Get best bridge for asset between chains."""
        suitable_bridges = []
        
        for bridge in self.bridges.values():
            if (bridge.source_chain == source_chain and 
                bridge.target_chain == target_chain and
                asset in bridge.supported_assets and
                bridge.is_active):
                suitable_bridges.append(bridge)
        
        if not suitable_bridges:
            return None
        
        # Return bridge with lowest fees
        return min(suitable_bridges, key=lambda b: b.fee_percentage)
    
    def calculate_bridge_cost(self, bridge: BridgeInfo, amount: float) -> float:
        """Calculate total bridge cost."""
        return bridge.base_fee + (amount * bridge.fee_percentage)
    
    def get_supported_routes(self, asset: str) -> List[Tuple[ChainType, ChainType, str]]:
        """Get all supported routes for an asset."""
        routes = []
        
        for bridge in self.bridges.values():
            if asset in bridge.supported_assets and bridge.is_active:
                routes.append((bridge.source_chain, bridge.target_chain, bridge.bridge_name))
        
        return routes


class ArbitrageCalculator:
    """Calculate arbitrage opportunities and optimal execution."""
    
    def __init__(self):
        self.price_monitor = CrossChainPriceMonitor()
        self.bridge_manager = BridgeManager()
    
    def calculate_optimal_trade_size(self, source_pool: LiquidityPool, 
                                   target_pool: LiquidityPool,
                                   price_difference: float) -> float:
        """Calculate optimal trade size for arbitrage."""
        # Simplified calculation - in practice would use more complex optimization
        
        # Consider liquidity constraints
        max_source_trade = source_pool.reserve0 * 0.1  # Max 10% of reserves
        max_target_trade = target_pool.reserve0 * 0.1
        
        # Consider price impact
        optimal_size = min(max_source_trade, max_target_trade)
        
        # Adjust based on price difference (higher difference = larger trade)
        size_multiplier = min(2.0, price_difference / 100)  # Cap at 2x
        optimal_size *= size_multiplier
        
        return max(100, optimal_size)  # Minimum $100 trade
    
    def estimate_execution_time(self, source_chain: ChainType, target_chain: ChainType,
                              asset: str) -> float:
        """Estimate total execution time in seconds."""
        bridge = self.bridge_manager.get_bridge(source_chain, target_chain, asset)
        
        if not bridge:
            return float('inf')  # No bridge available
        
        # Base execution times (seconds)
        chain_times = {
            ChainType.ETHEREUM: 60,  # ~1 minute for confirmation
            ChainType.BSC: 15,       # ~15 seconds
            ChainType.POLYGON: 10,   # ~10 seconds
            ChainType.ARBITRUM: 5,   # ~5 seconds
            ChainType.OPTIMISM: 5,   # ~5 seconds
            ChainType.AVALANCHE: 3   # ~3 seconds
        }
        
        source_time = chain_times.get(source_chain, 30)
        target_time = chain_times.get(target_chain, 30)
        bridge_time = bridge.estimated_time_minutes * 60
        
        return source_time + bridge_time + target_time
    
    def calculate_gas_costs(self, chain: ChainType, complexity: str = "medium") -> float:
        """Estimate gas costs for different chains."""
        # Base gas costs in USD (simplified estimates)
        base_costs = {
            ChainType.ETHEREUM: {'simple': 20, 'medium': 50, 'complex': 100},
            ChainType.BSC: {'simple': 1, 'medium': 3, 'complex': 8},
            ChainType.POLYGON: {'simple': 0.1, 'medium': 0.5, 'complex': 2},
            ChainType.ARBITRUM: {'simple': 2, 'medium': 5, 'complex': 15},
            ChainType.OPTIMISM: {'simple': 2, 'medium': 5, 'complex': 15},
            ChainType.AVALANCHE: {'simple': 1, 'medium': 3, 'complex': 10}
        }
        
        return base_costs.get(chain, {'simple': 10, 'medium': 25, 'complex': 50})[complexity]


class CrossChainArbitrage:
    """Main cross-chain arbitrage engine."""
    
    def __init__(self):
        self.calculator = ArbitrageCalculator()
        self.opportunities: Dict[str, ArbitrageOpportunity] = {}
        
    def scan_arbitrage_opportunities(self, pools: List[LiquidityPool],
                                   min_profit_percentage: float = 2.0) -> List[ArbitrageOpportunity]:
        """Scan for cross-chain arbitrage opportunities."""
        opportunities = []
        
        # Update price monitor with pool data
        for pool in pools:
            # Use token0 price as reference
            if pool.token0_price_usd > 0:
                self.calculator.price_monitor.update_price(
                    pool.token0_symbol, pool.chain, pool.token0_price_usd
                )
            if pool.token1_price_usd > 0:
                self.calculator.price_monitor.update_price(
                    pool.token1_symbol, pool.chain, pool.token1_price_usd
                )
        
        # Find arbitrage pairs
        arbitrage_pairs = self.calculator.price_monitor.get_all_arbitrage_pairs(min_profit_percentage)
        
        for pair in arbitrage_pairs:
            opportunity = self._create_arbitrage_opportunity(pair, pools)
            if opportunity and opportunity.net_profit_percentage >= min_profit_percentage:
                opportunities.append(opportunity)
        
        # Sort by net profit percentage
        opportunities.sort(key=lambda x: x.net_profit_percentage, reverse=True)
        
        # Cache opportunities
        for opp in opportunities:
            self.opportunities[opp.opportunity_id] = opp
        
        logger.info(f"Found {len(opportunities)} cross-chain arbitrage opportunities")
        return opportunities
    
    def _create_arbitrage_opportunity(self, pair: Dict[str, Any], 
                                    pools: List[LiquidityPool]) -> Optional[ArbitrageOpportunity]:
        """Create arbitrage opportunity from price pair."""
        try:
            asset = pair['asset']
            buy_chain = pair['buy_chain']
            sell_chain = pair['sell_chain']
            
            # Find relevant pools
            buy_pool = self._find_pool_for_asset(pools, asset, buy_chain)
            sell_pool = self._find_pool_for_asset(pools, asset, sell_chain)
            
            if not buy_pool or not sell_pool:
                return None
            
            # Check bridge availability
            bridge = self.calculator.bridge_manager.get_bridge(buy_chain, sell_chain, asset)
            if not bridge:
                return None
            
            # Calculate optimal trade size
            optimal_size = self.calculator.calculate_optimal_trade_size(
                buy_pool, sell_pool, pair['price_difference_percentage']
            )
            
            # Calculate costs
            gas_cost_source = self.calculator.calculate_gas_costs(buy_chain, "medium")
            gas_cost_target = self.calculator.calculate_gas_costs(sell_chain, "medium")
            bridge_fee = self.calculator.bridge_manager.calculate_bridge_cost(bridge, optimal_size)
            
            # Estimate profit
            buy_price = pair['buy_price']
            sell_price = pair['sell_price']
            gross_profit = (sell_price - buy_price) * (optimal_size / buy_price)
            
            # Estimate slippage (simplified)
            slippage_source = min(5.0, (optimal_size / buy_pool.tvl_usd) * 100)
            slippage_target = min(5.0, (optimal_size / sell_pool.tvl_usd) * 100)
            
            # Adjust for slippage
            slippage_cost = optimal_size * (slippage_source + slippage_target) / 100
            net_profit = gross_profit - slippage_cost
            
            # Execution time
            execution_time = self.calculator.estimate_execution_time(buy_chain, sell_chain, asset)
            
            # Risk assessment
            liquidity_risk = max(slippage_source, slippage_target)
            bridge_risk = 100 - bridge.security_score
            execution_risk = min(50, execution_time / 60)  # Higher risk for longer execution
            
            opportunity_id = f"arb_{asset}_{buy_chain.value}_{sell_chain.value}_{int(time.time())}"
            
            opportunity = ArbitrageOpportunity(
                opportunity_id=opportunity_id,
                arbitrage_type=ArbitrageType.CROSS_CHAIN,
                source_chain=buy_chain,
                target_chain=sell_chain,
                source_protocol=buy_pool.protocol,
                target_protocol=sell_pool.protocol,
                asset_symbol=asset,
                asset_address_source=buy_pool.token0_address if buy_pool.token0_symbol == asset else buy_pool.token1_address,
                asset_address_target=sell_pool.token0_address if sell_pool.token0_symbol == asset else sell_pool.token1_address,
                source_price=buy_price,
                target_price=sell_price,
                price_difference=sell_price - buy_price,
                price_difference_percentage=pair['price_difference_percentage'],
                optimal_trade_size=optimal_size,
                estimated_profit=net_profit,
                estimated_profit_percentage=(net_profit / optimal_size) * 100,
                gas_cost_source=gas_cost_source,
                gas_cost_target=gas_cost_target,
                bridge_fee=bridge_fee,
                slippage_source=slippage_source,
                slippage_target=slippage_target,
                execution_time_estimate=execution_time,
                opportunity_window=300,  # 5 minutes default
                liquidity_risk=liquidity_risk,
                bridge_risk=bridge_risk,
                execution_risk=execution_risk,
                discovered_at=time.time(),
                last_updated=time.time()
            )
            
            return opportunity
            
        except Exception as e:
            logger.error(f"Error creating arbitrage opportunity: {e}")
            return None
    
    def _find_pool_for_asset(self, pools: List[LiquidityPool], 
                           asset: str, chain: ChainType) -> Optional[LiquidityPool]:
        """Find pool containing asset on specific chain."""
        for pool in pools:
            if (pool.chain == chain and 
                (pool.token0_symbol == asset or pool.token1_symbol == asset) and
                pool.is_active):
                return pool
        return None
    
    def get_opportunity_summary(self) -> Dict[str, Any]:
        """Get summary of all arbitrage opportunities."""
        if not self.opportunities:
            return {'total_opportunities': 0}
        
        opportunities = list(self.opportunities.values())
        executable_opportunities = [opp for opp in opportunities if opp.is_executable]
        
        # Group by type
        by_type = defaultdict(list)
        for opp in executable_opportunities:
            by_type[opp.arbitrage_type.value].append(opp)
        
        # Group by asset
        by_asset = defaultdict(list)
        for opp in executable_opportunities:
            by_asset[opp.asset_symbol].append(opp)
        
        return {
            'total_opportunities': len(opportunities),
            'executable_opportunities': len(executable_opportunities),
            'total_potential_profit': sum(opp.net_profit for opp in executable_opportunities),
            'average_profit_percentage': np.mean([opp.net_profit_percentage for opp in executable_opportunities]) if executable_opportunities else 0,
            'opportunities_by_type': {
                arb_type: len(opps) for arb_type, opps in by_type.items()
            },
            'opportunities_by_asset': {
                asset: len(opps) for asset, opps in by_asset.items()
            },
            'best_opportunity': max(executable_opportunities, key=lambda x: x.net_profit_percentage) if executable_opportunities else None
        }


# Global instance
cross_chain_arbitrage = CrossChainArbitrage()
