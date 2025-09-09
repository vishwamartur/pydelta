"""
Automated Market Maker (AMM) Engine.
Advanced AMM analytics, arbitrage detection, and optimal routing.
"""
import math
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

from .protocols import ChainType, ProtocolInfo

import structlog
logger = structlog.get_logger(__name__)


class AMMType(Enum):
    """AMM algorithm types."""
    CONSTANT_PRODUCT = "constant_product"  # x * y = k (Uniswap V2)
    CONSTANT_SUM = "constant_sum"  # x + y = k
    CONSTANT_MEAN = "constant_mean"  # Balancer weighted pools
    STABLE_SWAP = "stable_swap"  # Curve stable pools
    CONCENTRATED_LIQUIDITY = "concentrated_liquidity"  # Uniswap V3


@dataclass
class LiquidityPool:
    """Liquidity pool representation."""
    pool_id: str
    protocol: str
    chain: ChainType
    amm_type: AMMType
    
    # Token information
    token0_symbol: str
    token1_symbol: str
    token0_address: str
    token1_address: str
    token0_decimals: int = 18
    token1_decimals: int = 18
    
    # Pool state
    reserve0: float = 0.0
    reserve1: float = 0.0
    total_supply: float = 0.0
    fee_rate: float = 0.003  # 0.3% default
    
    # Pricing
    token0_price_usd: float = 0.0
    token1_price_usd: float = 0.0
    
    # Pool metrics
    tvl_usd: float = 0.0
    volume_24h: float = 0.0
    fees_24h: float = 0.0
    apy: float = 0.0
    
    # Concentrated liquidity (Uniswap V3)
    tick_current: Optional[int] = None
    tick_lower: Optional[int] = None
    tick_upper: Optional[int] = None
    sqrt_price: Optional[float] = None
    
    # Metadata
    created_at: float = 0.0
    last_updated: float = 0.0
    is_active: bool = True
    
    @property
    def pair_symbol(self) -> str:
        """Get trading pair symbol."""
        return f"{self.token0_symbol}/{self.token1_symbol}"
    
    @property
    def price_token0_in_token1(self) -> float:
        """Get price of token0 in terms of token1."""
        if self.reserve1 > 0:
            return self.reserve0 / self.reserve1
        return 0.0
    
    @property
    def price_token1_in_token0(self) -> float:
        """Get price of token1 in terms of token0."""
        if self.reserve0 > 0:
            return self.reserve1 / self.reserve0
        return 0.0


@dataclass
class SwapQuote:
    """Swap quote information."""
    pool: LiquidityPool
    input_token: str
    output_token: str
    input_amount: float
    output_amount: float
    price_impact: float
    fee_amount: float
    slippage: float
    route: List[str] = field(default_factory=list)
    gas_estimate: float = 0.0
    
    @property
    def effective_price(self) -> float:
        """Get effective price including fees."""
        if self.output_amount > 0:
            return self.input_amount / self.output_amount
        return 0.0


class AMMCalculator:
    """AMM mathematical calculations."""
    
    @staticmethod
    def constant_product_swap(reserve_in: float, reserve_out: float, 
                            amount_in: float, fee_rate: float = 0.003) -> Tuple[float, float]:
        """Calculate constant product swap (Uniswap V2 style)."""
        if reserve_in <= 0 or reserve_out <= 0 or amount_in <= 0:
            return 0.0, 0.0
        
        # Apply fee
        amount_in_with_fee = amount_in * (1 - fee_rate)
        
        # x * y = k formula
        # (x + Δx) * (y - Δy) = x * y
        # Δy = (y * Δx) / (x + Δx)
        amount_out = (reserve_out * amount_in_with_fee) / (reserve_in + amount_in_with_fee)
        
        # Price impact
        price_before = reserve_out / reserve_in
        price_after = (reserve_out - amount_out) / (reserve_in + amount_in)
        price_impact = abs(price_after - price_before) / price_before
        
        return amount_out, price_impact
    
    @staticmethod
    def constant_sum_swap(reserve_in: float, reserve_out: float, 
                         amount_in: float, fee_rate: float = 0.003) -> Tuple[float, float]:
        """Calculate constant sum swap."""
        if reserve_in <= 0 or reserve_out <= 0 or amount_in <= 0:
            return 0.0, 0.0
        
        # Apply fee
        amount_out = amount_in * (1 - fee_rate)
        
        # Price impact is minimal for constant sum
        price_impact = 0.0
        
        return amount_out, price_impact
    
    @staticmethod
    def stable_swap(reserve_in: float, reserve_out: float, amount_in: float,
                   amplification: float = 100, fee_rate: float = 0.0004) -> Tuple[float, float]:
        """Calculate stable swap (Curve style) - simplified."""
        if reserve_in <= 0 or reserve_out <= 0 or amount_in <= 0:
            return 0.0, 0.0
        
        # Simplified stable swap calculation
        # In practice, this involves solving complex equations
        total_reserves = reserve_in + reserve_out
        
        # Apply amplification factor for stable assets
        effective_amount = amount_in * (1 - fee_rate)
        
        # Approximate calculation
        amount_out = effective_amount * (reserve_out / total_reserves)
        
        # Stable swaps have very low price impact
        price_impact = abs(amount_in - amount_out) / (reserve_in + reserve_out)
        
        return amount_out, price_impact
    
    @staticmethod
    def calculate_liquidity_value(reserve0: float, reserve1: float, 
                                total_supply: float, lp_tokens: float) -> Tuple[float, float]:
        """Calculate liquidity position value."""
        if total_supply <= 0:
            return 0.0, 0.0
        
        share = lp_tokens / total_supply
        token0_amount = reserve0 * share
        token1_amount = reserve1 * share
        
        return token0_amount, token1_amount
    
    @staticmethod
    def calculate_impermanent_loss(price_ratio_initial: float, 
                                 price_ratio_current: float) -> float:
        """Calculate impermanent loss percentage."""
        if price_ratio_initial <= 0:
            return 0.0
        
        # IL = 2 * sqrt(price_ratio) / (1 + price_ratio) - 1
        ratio = price_ratio_current / price_ratio_initial
        il = 2 * math.sqrt(ratio) / (1 + ratio) - 1
        
        return abs(il) * 100  # Return as percentage


class AMMArbitrageDetector:
    """Detect arbitrage opportunities across AMMs."""
    
    def __init__(self, min_profit_threshold: float = 0.01):
        self.min_profit_threshold = min_profit_threshold  # 1% minimum profit
        
    def find_arbitrage_opportunities(self, pools: List[LiquidityPool], 
                                   token_pair: Tuple[str, str]) -> List[Dict[str, Any]]:
        """Find arbitrage opportunities for a token pair."""
        token0, token1 = token_pair
        opportunities = []
        
        # Find pools with the token pair
        relevant_pools = []
        for pool in pools:
            if ((pool.token0_symbol == token0 and pool.token1_symbol == token1) or
                (pool.token0_symbol == token1 and pool.token1_symbol == token0)):
                relevant_pools.append(pool)
        
        if len(relevant_pools) < 2:
            return opportunities
        
        # Compare prices across pools
        for i, pool1 in enumerate(relevant_pools):
            for pool2 in relevant_pools[i+1:]:
                arb_opportunity = self._calculate_arbitrage(pool1, pool2, token0, token1)
                if arb_opportunity and arb_opportunity['profit_percentage'] >= self.min_profit_threshold:
                    opportunities.append(arb_opportunity)
        
        # Sort by profit percentage
        opportunities.sort(key=lambda x: x['profit_percentage'], reverse=True)
        
        return opportunities
    
    def _calculate_arbitrage(self, pool1: LiquidityPool, pool2: LiquidityPool,
                           token0: str, token1: str) -> Optional[Dict[str, Any]]:
        """Calculate arbitrage between two pools."""
        try:
            # Get prices from both pools
            price1 = self._get_pool_price(pool1, token0, token1)
            price2 = self._get_pool_price(pool2, token0, token1)
            
            if price1 <= 0 or price2 <= 0:
                return None
            
            # Determine arbitrage direction
            if price1 > price2:
                buy_pool = pool2
                sell_pool = pool1
                price_diff = price1 - price2
            else:
                buy_pool = pool1
                sell_pool = pool2
                price_diff = price2 - price1
            
            # Calculate potential profit
            profit_percentage = (price_diff / min(price1, price2)) * 100
            
            # Estimate optimal trade size (simplified)
            optimal_size = min(buy_pool.reserve0, sell_pool.reserve0) * 0.1  # 10% of reserves
            
            # Calculate actual amounts with slippage
            buy_quote = self._get_swap_quote(buy_pool, token1, token0, optimal_size)
            sell_quote = self._get_swap_quote(sell_pool, token0, token1, buy_quote.output_amount)
            
            # Net profit after fees and slippage
            net_profit = sell_quote.output_amount - optimal_size
            net_profit_percentage = (net_profit / optimal_size) * 100 if optimal_size > 0 else 0
            
            return {
                'token_pair': f"{token0}/{token1}",
                'buy_pool': {
                    'protocol': buy_pool.protocol,
                    'pool_id': buy_pool.pool_id,
                    'price': self._get_pool_price(buy_pool, token0, token1)
                },
                'sell_pool': {
                    'protocol': sell_pool.protocol,
                    'pool_id': sell_pool.pool_id,
                    'price': self._get_pool_price(sell_pool, token0, token1)
                },
                'price_difference': price_diff,
                'profit_percentage': net_profit_percentage,
                'optimal_trade_size': optimal_size,
                'estimated_profit': net_profit,
                'buy_slippage': buy_quote.slippage,
                'sell_slippage': sell_quote.slippage,
                'total_fees': buy_quote.fee_amount + sell_quote.fee_amount
            }
            
        except Exception as e:
            logger.error(f"Error calculating arbitrage: {e}")
            return None
    
    def _get_pool_price(self, pool: LiquidityPool, token0: str, token1: str) -> float:
        """Get price of token0 in terms of token1."""
        if pool.token0_symbol == token0 and pool.token1_symbol == token1:
            return pool.price_token0_in_token1
        elif pool.token0_symbol == token1 and pool.token1_symbol == token0:
            return pool.price_token1_in_token0
        return 0.0
    
    def _get_swap_quote(self, pool: LiquidityPool, input_token: str, 
                       output_token: str, amount: float) -> SwapQuote:
        """Get swap quote for a pool."""
        # Determine input/output reserves
        if pool.token0_symbol == input_token:
            reserve_in, reserve_out = pool.reserve0, pool.reserve1
        else:
            reserve_in, reserve_out = pool.reserve1, pool.reserve0
        
        # Calculate swap based on AMM type
        if pool.amm_type == AMMType.CONSTANT_PRODUCT:
            amount_out, price_impact = AMMCalculator.constant_product_swap(
                reserve_in, reserve_out, amount, pool.fee_rate
            )
        elif pool.amm_type == AMMType.STABLE_SWAP:
            amount_out, price_impact = AMMCalculator.stable_swap(
                reserve_in, reserve_out, amount, fee_rate=pool.fee_rate
            )
        else:
            amount_out, price_impact = AMMCalculator.constant_product_swap(
                reserve_in, reserve_out, amount, pool.fee_rate
            )
        
        fee_amount = amount * pool.fee_rate
        slippage = price_impact * 100  # Convert to percentage
        
        return SwapQuote(
            pool=pool,
            input_token=input_token,
            output_token=output_token,
            input_amount=amount,
            output_amount=amount_out,
            price_impact=price_impact,
            fee_amount=fee_amount,
            slippage=slippage
        )


class AMMEngine:
    """Main AMM engine for analytics and optimization."""
    
    def __init__(self):
        self.pools: Dict[str, LiquidityPool] = {}
        self.arbitrage_detector = AMMArbitrageDetector()
        self.calculator = AMMCalculator()
        
    def add_pool(self, pool: LiquidityPool):
        """Add liquidity pool to engine."""
        self.pools[pool.pool_id] = pool
        logger.info(f"Added pool: {pool.pair_symbol} on {pool.protocol}")
    
    def get_pool(self, pool_id: str) -> Optional[LiquidityPool]:
        """Get pool by ID."""
        return self.pools.get(pool_id)
    
    def get_pools_by_pair(self, token0: str, token1: str) -> List[LiquidityPool]:
        """Get all pools for a token pair."""
        pools = []
        for pool in self.pools.values():
            if ((pool.token0_symbol == token0 and pool.token1_symbol == token1) or
                (pool.token0_symbol == token1 and pool.token1_symbol == token0)):
                pools.append(pool)
        return pools
    
    def get_best_swap_route(self, input_token: str, output_token: str, 
                           amount: float) -> Optional[SwapQuote]:
        """Find best swap route across all pools."""
        best_quote = None
        best_output = 0.0
        
        # Direct swaps
        direct_pools = self.get_pools_by_pair(input_token, output_token)
        for pool in direct_pools:
            quote = self.arbitrage_detector._get_swap_quote(pool, input_token, output_token, amount)
            if quote.output_amount > best_output:
                best_output = quote.output_amount
                best_quote = quote
        
        # TODO: Multi-hop routing (A -> B -> C)
        # This would involve finding intermediate tokens and calculating optimal paths
        
        return best_quote
    
    def calculate_pool_metrics(self, pool_id: str) -> Dict[str, Any]:
        """Calculate comprehensive pool metrics."""
        pool = self.get_pool(pool_id)
        if not pool:
            return {}
        
        # Basic metrics
        total_liquidity_usd = pool.tvl_usd
        
        # Price metrics
        token0_price = pool.price_token0_in_token1
        token1_price = pool.price_token1_in_token0
        
        # Volume metrics
        volume_to_liquidity = pool.volume_24h / total_liquidity_usd if total_liquidity_usd > 0 else 0
        
        # Fee metrics
        fee_apy = (pool.fees_24h * 365 / total_liquidity_usd * 100) if total_liquidity_usd > 0 else 0
        
        # Liquidity depth analysis
        depth_analysis = self._analyze_liquidity_depth(pool)
        
        return {
            'pool_id': pool_id,
            'pair': pool.pair_symbol,
            'protocol': pool.protocol,
            'chain': pool.chain.value,
            'amm_type': pool.amm_type.value,
            'total_liquidity_usd': total_liquidity_usd,
            'volume_24h': pool.volume_24h,
            'volume_to_liquidity_ratio': volume_to_liquidity,
            'fees_24h': pool.fees_24h,
            'fee_apy': fee_apy,
            'current_price': {
                f'{pool.token0_symbol}_per_{pool.token1_symbol}': token0_price,
                f'{pool.token1_symbol}_per_{pool.token0_symbol}': token1_price
            },
            'reserves': {
                pool.token0_symbol: pool.reserve0,
                pool.token1_symbol: pool.reserve1
            },
            'depth_analysis': depth_analysis,
            'fee_rate': pool.fee_rate * 100,  # Convert to percentage
            'is_active': pool.is_active
        }
    
    def _analyze_liquidity_depth(self, pool: LiquidityPool) -> Dict[str, Any]:
        """Analyze liquidity depth for different trade sizes."""
        trade_sizes = [100, 1000, 10000, 100000]  # USD values
        depth_analysis = {}
        
        for size_usd in trade_sizes:
            # Convert USD to token amounts (simplified)
            if pool.token0_price_usd > 0:
                size_token0 = size_usd / pool.token0_price_usd
                quote = self.arbitrage_detector._get_swap_quote(
                    pool, pool.token0_symbol, pool.token1_symbol, size_token0
                )
                depth_analysis[f'${size_usd}_trade'] = {
                    'price_impact': quote.price_impact * 100,
                    'slippage': quote.slippage,
                    'output_amount': quote.output_amount
                }
        
        return depth_analysis
    
    def find_all_arbitrage_opportunities(self, min_profit: float = 1.0) -> List[Dict[str, Any]]:
        """Find all arbitrage opportunities across pools."""
        self.arbitrage_detector.min_profit_threshold = min_profit
        
        # Get unique token pairs
        token_pairs = set()
        for pool in self.pools.values():
            pair = tuple(sorted([pool.token0_symbol, pool.token1_symbol]))
            token_pairs.add(pair)
        
        all_opportunities = []
        for token_pair in token_pairs:
            opportunities = self.arbitrage_detector.find_arbitrage_opportunities(
                list(self.pools.values()), token_pair
            )
            all_opportunities.extend(opportunities)
        
        # Sort by profit
        all_opportunities.sort(key=lambda x: x['profit_percentage'], reverse=True)
        
        return all_opportunities
    
    def get_pool_statistics(self) -> Dict[str, Any]:
        """Get comprehensive pool statistics."""
        if not self.pools:
            return {}
        
        pools = list(self.pools.values())
        active_pools = [p for p in pools if p.is_active]
        
        # Aggregate metrics
        total_tvl = sum(p.tvl_usd for p in active_pools)
        total_volume = sum(p.volume_24h for p in active_pools)
        total_fees = sum(p.fees_24h for p in active_pools)
        
        # Group by protocol
        by_protocol = defaultdict(list)
        for pool in active_pools:
            by_protocol[pool.protocol].append(pool)
        
        # Group by chain
        by_chain = defaultdict(list)
        for pool in active_pools:
            by_chain[pool.chain.value].append(pool)
        
        # Group by AMM type
        by_amm_type = defaultdict(list)
        for pool in active_pools:
            by_amm_type[pool.amm_type.value].append(pool)
        
        return {
            'total_pools': len(pools),
            'active_pools': len(active_pools),
            'total_tvl_usd': total_tvl,
            'total_volume_24h': total_volume,
            'total_fees_24h': total_fees,
            'average_fee_rate': np.mean([p.fee_rate for p in active_pools]) * 100,
            'pools_by_protocol': {
                protocol: {
                    'count': len(protocol_pools),
                    'tvl': sum(p.tvl_usd for p in protocol_pools),
                    'volume': sum(p.volume_24h for p in protocol_pools)
                }
                for protocol, protocol_pools in by_protocol.items()
            },
            'pools_by_chain': {
                chain: {
                    'count': len(chain_pools),
                    'tvl': sum(p.tvl_usd for p in chain_pools)
                }
                for chain, chain_pools in by_chain.items()
            },
            'pools_by_amm_type': {
                amm_type: len(type_pools)
                for amm_type, type_pools in by_amm_type.items()
            }
        }
    
    def simulate_liquidity_provision(self, pool_id: str, token0_amount: float, 
                                   token1_amount: float, days: int = 30) -> Dict[str, Any]:
        """Simulate liquidity provision returns."""
        pool = self.get_pool(pool_id)
        if not pool:
            return {'error': 'Pool not found'}
        
        # Calculate LP tokens received
        if pool.total_supply > 0:
            lp_tokens = min(
                token0_amount / pool.reserve0 * pool.total_supply,
                token1_amount / pool.reserve1 * pool.total_supply
            )
        else:
            lp_tokens = math.sqrt(token0_amount * token1_amount)
        
        # Calculate share of pool
        pool_share = lp_tokens / (pool.total_supply + lp_tokens)
        
        # Estimate daily fees
        daily_fees = pool.fees_24h * pool_share
        
        # Estimate returns
        fee_returns = daily_fees * days
        fee_apy = (daily_fees * 365) / (token0_amount * pool.token0_price_usd + 
                                       token1_amount * pool.token1_price_usd) * 100
        
        # Impermanent loss simulation (simplified)
        # Assume 20% price change scenario
        il_20_percent = self.calculator.calculate_impermanent_loss(1.0, 1.2)
        
        return {
            'pool_id': pool_id,
            'pair': pool.pair_symbol,
            'lp_tokens_received': lp_tokens,
            'pool_share_percentage': pool_share * 100,
            'estimated_daily_fees': daily_fees,
            'estimated_fees_period': fee_returns,
            'estimated_fee_apy': fee_apy,
            'impermanent_loss_20pct_scenario': il_20_percent,
            'simulation_days': days,
            'initial_value_usd': token0_amount * pool.token0_price_usd + token1_amount * pool.token1_price_usd
        }


# Global instance
amm_engine = AMMEngine()
