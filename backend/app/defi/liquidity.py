"""
Liquidity Pool Analysis and Optimization.
Advanced analytics for liquidity provision strategies.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict
import math
import warnings
warnings.filterwarnings('ignore')

from .amm import LiquidityPool, AMMType
from .protocols import ChainType

import structlog
logger = structlog.get_logger(__name__)


class LiquidityStrategy(Enum):
    """Liquidity provision strategies."""
    PASSIVE = "passive"  # Full range liquidity
    ACTIVE = "active"  # Concentrated liquidity management
    RANGE_BOUND = "range_bound"  # Specific price range
    DELTA_NEUTRAL = "delta_neutral"  # Hedged position
    YIELD_FARMING = "yield_farming"  # Reward token focused


@dataclass
class LiquidityPosition:
    """Liquidity position representation."""
    position_id: str
    pool: LiquidityPool
    strategy: LiquidityStrategy
    
    # Position details
    token0_amount: float
    token1_amount: float
    lp_tokens: float
    entry_price: float
    entry_timestamp: float
    
    # Range (for concentrated liquidity)
    price_lower: Optional[float] = None
    price_upper: Optional[float] = None
    
    # Performance tracking
    fees_earned: float = 0.0
    rewards_earned: float = 0.0
    impermanent_loss: float = 0.0
    total_return: float = 0.0
    
    # Status
    is_active: bool = True
    last_updated: float = 0.0
    
    @property
    def initial_value_usd(self) -> float:
        """Get initial position value in USD."""
        return (self.token0_amount * self.pool.token0_price_usd + 
                self.token1_amount * self.pool.token1_price_usd)
    
    @property
    def current_value_usd(self) -> float:
        """Get current position value in USD."""
        # Calculate current token amounts based on LP tokens
        if self.pool.total_supply > 0:
            share = self.lp_tokens / self.pool.total_supply
            current_token0 = self.pool.reserve0 * share
            current_token1 = self.pool.reserve1 * share
            
            return (current_token0 * self.pool.token0_price_usd + 
                   current_token1 * self.pool.token1_price_usd)
        return 0.0
    
    @property
    def pnl_usd(self) -> float:
        """Get P&L in USD."""
        return self.current_value_usd + self.fees_earned + self.rewards_earned - self.initial_value_usd


@dataclass
class LiquidityAnalysis:
    """Comprehensive liquidity analysis results."""
    pool_id: str
    analysis_timestamp: float
    
    # Pool metrics
    total_liquidity_usd: float
    volume_to_liquidity_ratio: float
    fee_apy: float
    reward_apy: float = 0.0
    
    # Risk metrics
    impermanent_loss_risk: float = 0.0
    volatility_risk: float = 0.0
    concentration_risk: float = 0.0
    
    # Opportunity metrics
    capital_efficiency: float = 0.0
    yield_potential: float = 0.0
    arbitrage_frequency: float = 0.0

    # Risk score
    risk_score: float = 0.0  # 0-100 scale

    # Recommendations
    optimal_range: Optional[Tuple[float, float]] = None
    recommended_strategy: Optional[LiquidityStrategy] = None
    
    # Historical data
    price_history: List[float] = field(default_factory=list)
    volume_history: List[float] = field(default_factory=list)
    fee_history: List[float] = field(default_factory=list)


class LiquidityRiskCalculator:
    """Calculate liquidity provision risks."""
    
    @staticmethod
    def calculate_impermanent_loss_risk(price_history: List[float], 
                                      time_horizon_days: int = 30) -> float:
        """Calculate impermanent loss risk based on price volatility."""
        if len(price_history) < 2:
            return 0.0
        
        # Calculate returns
        returns = np.diff(np.log(price_history))
        
        # Annualized volatility
        volatility = np.std(returns) * np.sqrt(365)
        
        # Estimate maximum IL over time horizon
        # IL ≈ 0.5 * volatility^2 * time (simplified approximation)
        max_il_risk = 0.5 * (volatility ** 2) * (time_horizon_days / 365)
        
        return min(max_il_risk * 100, 50)  # Cap at 50%
    
    @staticmethod
    def calculate_concentration_risk(pool: LiquidityPool, 
                                   price_lower: Optional[float] = None,
                                   price_upper: Optional[float] = None) -> float:
        """Calculate concentration risk for range positions."""
        if not price_lower or not price_upper:
            return 0.0  # Full range has no concentration risk
        
        current_price = pool.price_token0_in_token1
        
        # Calculate range width relative to current price
        range_width = (price_upper - price_lower) / current_price
        
        # Higher concentration = higher risk
        concentration_risk = max(0, 100 - (range_width * 100))
        
        return min(concentration_risk, 100)
    
    @staticmethod
    def calculate_volatility_risk(price_history: List[float]) -> float:
        """Calculate volatility-based risk score."""
        if len(price_history) < 2:
            return 50.0  # Default medium risk
        
        returns = np.diff(np.log(price_history))
        volatility = np.std(returns) * np.sqrt(365)
        
        # Convert to risk score (0-100)
        risk_score = min(volatility * 100, 100)
        
        return risk_score


class LiquidityOptimizer:
    """Optimize liquidity provision strategies."""
    
    def __init__(self):
        self.risk_calculator = LiquidityRiskCalculator()
    
    def find_optimal_range(self, pool: LiquidityPool, 
                          price_history: List[float],
                          target_fee_capture: float = 0.8) -> Tuple[float, float]:
        """Find optimal price range for concentrated liquidity."""
        if len(price_history) < 10:
            # Default to ±20% range
            current_price = pool.price_token0_in_token1
            return current_price * 0.8, current_price * 1.2
        
        current_price = pool.price_token0_in_token1
        
        # Calculate price volatility
        returns = np.diff(np.log(price_history))
        volatility = np.std(returns)
        
        # Calculate range based on volatility and target fee capture
        # Wider range for higher volatility
        range_multiplier = volatility * 10  # Adjust based on volatility
        range_multiplier = max(0.1, min(range_multiplier, 0.5))  # Clamp between 10% and 50%
        
        # Adjust for target fee capture
        range_multiplier *= (2 - target_fee_capture)  # Narrower range for higher fee capture
        
        price_lower = current_price * (1 - range_multiplier)
        price_upper = current_price * (1 + range_multiplier)
        
        return price_lower, price_upper
    
    def calculate_capital_efficiency(self, pool: LiquidityPool,
                                   price_lower: Optional[float] = None,
                                   price_upper: Optional[float] = None) -> float:
        """Calculate capital efficiency of liquidity position."""
        if not price_lower or not price_upper:
            return 1.0  # Full range baseline
        
        current_price = pool.price_token0_in_token1
        
        # Calculate active liquidity ratio
        if price_lower <= current_price <= price_upper:
            # Position is in range
            range_width = price_upper - price_lower
            full_range_width = current_price * 2  # Approximate full range
            
            efficiency = full_range_width / range_width
            return min(efficiency, 10.0)  # Cap at 10x efficiency
        else:
            # Position is out of range
            return 0.0
    
    def recommend_strategy(self, analysis: LiquidityAnalysis) -> LiquidityStrategy:
        """Recommend optimal liquidity strategy."""
        # High volume/liquidity ratio + low volatility = Active management
        if (analysis.volume_to_liquidity_ratio > 1.0 and 
            analysis.volatility_risk < 30):
            return LiquidityStrategy.ACTIVE
        
        # High reward APY = Yield farming focus
        if analysis.reward_apy > analysis.fee_apy * 2:
            return LiquidityStrategy.YIELD_FARMING
        
        # High volatility = Delta neutral or passive
        if analysis.volatility_risk > 70:
            return LiquidityStrategy.DELTA_NEUTRAL
        
        # Medium volatility + decent fees = Range bound
        if (30 <= analysis.volatility_risk <= 70 and 
            analysis.fee_apy > 5):
            return LiquidityStrategy.RANGE_BOUND
        
        # Default to passive
        return LiquidityStrategy.PASSIVE
    
    def optimize_position_sizing(self, pool: LiquidityPool, 
                                total_capital_usd: float,
                                risk_tolerance: float = 0.5) -> Dict[str, float]:
        """Optimize position sizing based on risk tolerance."""
        # Calculate optimal allocation based on Sharpe ratio and risk
        fee_apy = (pool.fees_24h * 365 / pool.tvl_usd * 100) if pool.tvl_usd > 0 else 0
        
        # Estimate volatility from pool metrics (simplified)
        volume_volatility = pool.volume_24h / pool.tvl_usd if pool.tvl_usd > 0 else 0
        estimated_volatility = min(volume_volatility * 50, 100)  # Rough estimate
        
        # Risk-adjusted allocation
        if estimated_volatility > 0:
            sharpe_proxy = fee_apy / estimated_volatility
            optimal_allocation = risk_tolerance * sharpe_proxy
        else:
            optimal_allocation = risk_tolerance * 0.5
        
        # Clamp allocation
        optimal_allocation = max(0.1, min(optimal_allocation, 1.0))
        
        position_size_usd = total_capital_usd * optimal_allocation
        
        # Split between tokens based on current pool ratio
        total_pool_value = (pool.reserve0 * pool.token0_price_usd + 
                           pool.reserve1 * pool.token1_price_usd)
        
        if total_pool_value > 0:
            token0_ratio = (pool.reserve0 * pool.token0_price_usd) / total_pool_value
            token1_ratio = (pool.reserve1 * pool.token1_price_usd) / total_pool_value
        else:
            token0_ratio = token1_ratio = 0.5
        
        return {
            'total_position_usd': position_size_usd,
            'token0_amount': (position_size_usd * token0_ratio) / pool.token0_price_usd,
            'token1_amount': (position_size_usd * token1_ratio) / pool.token1_price_usd,
            'allocation_percentage': optimal_allocation * 100,
            'estimated_apy': fee_apy,
            'risk_score': estimated_volatility
        }


class LiquidityPoolAnalyzer:
    """Main liquidity pool analyzer."""
    
    def __init__(self):
        self.optimizer = LiquidityOptimizer()
        self.risk_calculator = LiquidityRiskCalculator()
        self.positions: Dict[str, LiquidityPosition] = {}
        
    def analyze_pool(self, pool: LiquidityPool, 
                    price_history: List[float] = None,
                    volume_history: List[float] = None) -> LiquidityAnalysis:
        """Perform comprehensive pool analysis."""
        if price_history is None:
            price_history = []
        if volume_history is None:
            volume_history = []
        
        # Basic pool metrics
        total_liquidity_usd = pool.tvl_usd
        volume_to_liquidity = pool.volume_24h / total_liquidity_usd if total_liquidity_usd > 0 else 0
        fee_apy = (pool.fees_24h * 365 / total_liquidity_usd * 100) if total_liquidity_usd > 0 else 0
        
        # Risk calculations
        il_risk = self.risk_calculator.calculate_impermanent_loss_risk(price_history)
        volatility_risk = self.risk_calculator.calculate_volatility_risk(price_history)
        concentration_risk = 0.0  # Default for full range
        
        # Opportunity metrics
        capital_efficiency = 1.0  # Baseline for full range
        yield_potential = fee_apy + pool.apy  # Include reward APY if available
        
        # Arbitrage frequency (simplified estimate)
        arbitrage_frequency = min(volume_to_liquidity * 10, 100)
        
        # Overall risk score
        risk_score = (il_risk + volatility_risk + concentration_risk) / 3
        
        # Find optimal range
        optimal_range = self.optimizer.find_optimal_range(pool, price_history)
        
        analysis = LiquidityAnalysis(
            pool_id=pool.pool_id,
            analysis_timestamp=time.time(),
            total_liquidity_usd=total_liquidity_usd,
            volume_to_liquidity_ratio=volume_to_liquidity,
            fee_apy=fee_apy,
            reward_apy=pool.apy,
            impermanent_loss_risk=il_risk,
            volatility_risk=volatility_risk,
            concentration_risk=concentration_risk,
            capital_efficiency=capital_efficiency,
            yield_potential=yield_potential,
            arbitrage_frequency=arbitrage_frequency,
            optimal_range=optimal_range,
            risk_score=risk_score,
            price_history=price_history[-100:],  # Keep last 100 points
            volume_history=volume_history[-100:],
            fee_history=[]  # Would be populated with historical fee data
        )
        
        # Recommend strategy
        analysis.recommended_strategy = self.optimizer.recommend_strategy(analysis)
        
        return analysis
    
    def compare_pools(self, pools: List[LiquidityPool]) -> Dict[str, Any]:
        """Compare multiple pools for liquidity provision."""
        if not pools:
            return {}
        
        analyses = []
        for pool in pools:
            analysis = self.analyze_pool(pool)
            analyses.append(analysis)
        
        # Sort by yield potential
        analyses.sort(key=lambda x: x.yield_potential, reverse=True)
        
        # Calculate rankings
        rankings = {
            'by_yield': [(a.pool_id, a.yield_potential) for a in analyses],
            'by_risk': sorted([(a.pool_id, a.risk_score) for a in analyses], 
                            key=lambda x: x[1]),
            'by_capital_efficiency': sorted([(a.pool_id, a.capital_efficiency) for a in analyses], 
                                          key=lambda x: x[1], reverse=True),
            'by_volume_ratio': sorted([(a.pool_id, a.volume_to_liquidity_ratio) for a in analyses], 
                                    key=lambda x: x[1], reverse=True)
        }
        
        # Summary statistics
        summary = {
            'total_pools_analyzed': len(analyses),
            'average_yield': np.mean([a.yield_potential for a in analyses]),
            'average_risk': np.mean([a.risk_score for a in analyses]),
            'best_yield_pool': analyses[0].pool_id if analyses else None,
            'lowest_risk_pool': min(analyses, key=lambda x: x.risk_score).pool_id if analyses else None,
            'most_efficient_pool': max(analyses, key=lambda x: x.capital_efficiency).pool_id if analyses else None
        }
        
        return {
            'summary': summary,
            'rankings': rankings,
            'detailed_analyses': {a.pool_id: a for a in analyses}
        }
    
    def create_liquidity_position(self, pool: LiquidityPool, 
                                token0_amount: float, token1_amount: float,
                                strategy: LiquidityStrategy = LiquidityStrategy.PASSIVE,
                                price_range: Optional[Tuple[float, float]] = None) -> LiquidityPosition:
        """Create a new liquidity position."""
        import time
        import uuid
        
        position_id = f"lp_{uuid.uuid4().hex[:8]}"
        
        # Calculate LP tokens (simplified)
        if pool.total_supply > 0:
            lp_tokens = min(
                token0_amount / pool.reserve0 * pool.total_supply,
                token1_amount / pool.reserve1 * pool.total_supply
            )
        else:
            lp_tokens = math.sqrt(token0_amount * token1_amount)
        
        position = LiquidityPosition(
            position_id=position_id,
            pool=pool,
            strategy=strategy,
            token0_amount=token0_amount,
            token1_amount=token1_amount,
            lp_tokens=lp_tokens,
            entry_price=pool.price_token0_in_token1,
            entry_timestamp=time.time(),
            price_lower=price_range[0] if price_range else None,
            price_upper=price_range[1] if price_range else None
        )
        
        self.positions[position_id] = position
        logger.info(f"Created liquidity position {position_id} in {pool.pair_symbol}")
        
        return position
    
    def update_position_performance(self, position_id: str) -> Optional[LiquidityPosition]:
        """Update position performance metrics."""
        position = self.positions.get(position_id)
        if not position:
            return None
        
        # Calculate current impermanent loss
        current_price = position.pool.price_token0_in_token1
        entry_price = position.entry_price
        
        if entry_price > 0:
            price_ratio_change = current_price / entry_price
            il = 2 * math.sqrt(price_ratio_change) / (1 + price_ratio_change) - 1
            position.impermanent_loss = abs(il) * position.initial_value_usd
        
        # Estimate fees earned (simplified)
        days_active = (time.time() - position.entry_timestamp) / 86400
        pool_share = position.lp_tokens / position.pool.total_supply if position.pool.total_supply > 0 else 0
        estimated_daily_fees = position.pool.fees_24h * pool_share
        position.fees_earned = estimated_daily_fees * days_active
        
        # Calculate total return
        position.total_return = position.pnl_usd
        
        position.last_updated = time.time()
        
        return position
    
    def get_position_summary(self) -> Dict[str, Any]:
        """Get summary of all positions."""
        if not self.positions:
            return {'total_positions': 0}
        
        active_positions = [p for p in self.positions.values() if p.is_active]
        
        total_value = sum(p.current_value_usd for p in active_positions)
        total_pnl = sum(p.pnl_usd for p in active_positions)
        total_fees = sum(p.fees_earned for p in active_positions)
        
        return {
            'total_positions': len(self.positions),
            'active_positions': len(active_positions),
            'total_value_usd': total_value,
            'total_pnl_usd': total_pnl,
            'total_fees_earned': total_fees,
            'average_return': total_pnl / total_value * 100 if total_value > 0 else 0,
            'positions_by_strategy': {
                strategy.value: len([p for p in active_positions if p.strategy == strategy])
                for strategy in LiquidityStrategy
            }
        }
    
    def generate_liquidity_report(self, pool_ids: List[str] = None) -> Dict[str, Any]:
        """Generate comprehensive liquidity analysis report."""
        if pool_ids:
            positions = [p for p in self.positions.values() if p.pool.pool_id in pool_ids]
        else:
            positions = list(self.positions.values())
        
        if not positions:
            return {'error': 'No positions found'}
        
        # Update all positions
        for position in positions:
            self.update_position_performance(position.position_id)
        
        # Performance metrics
        total_invested = sum(p.initial_value_usd for p in positions)
        total_current = sum(p.current_value_usd for p in positions)
        total_fees = sum(p.fees_earned for p in positions)
        total_il = sum(p.impermanent_loss for p in positions)
        
        # Best and worst performers
        best_performer = max(positions, key=lambda p: p.total_return) if positions else None
        worst_performer = min(positions, key=lambda p: p.total_return) if positions else None
        
        return {
            'report_timestamp': time.time(),
            'positions_analyzed': len(positions),
            'performance_summary': {
                'total_invested_usd': total_invested,
                'total_current_value_usd': total_current,
                'total_fees_earned': total_fees,
                'total_impermanent_loss': total_il,
                'net_pnl': total_current + total_fees - total_invested - total_il,
                'roi_percentage': ((total_current + total_fees - total_invested) / total_invested * 100) if total_invested > 0 else 0
            },
            'best_performer': {
                'position_id': best_performer.position_id,
                'pool': best_performer.pool.pair_symbol,
                'return_usd': best_performer.total_return,
                'roi_percentage': (best_performer.total_return / best_performer.initial_value_usd * 100) if best_performer.initial_value_usd > 0 else 0
            } if best_performer else None,
            'worst_performer': {
                'position_id': worst_performer.position_id,
                'pool': worst_performer.pool.pair_symbol,
                'return_usd': worst_performer.total_return,
                'roi_percentage': (worst_performer.total_return / worst_performer.initial_value_usd * 100) if worst_performer.initial_value_usd > 0 else 0
            } if worst_performer else None,
            'strategy_breakdown': {
                strategy.value: {
                    'count': len([p for p in positions if p.strategy == strategy]),
                    'total_value': sum(p.current_value_usd for p in positions if p.strategy == strategy),
                    'avg_return': np.mean([p.total_return for p in positions if p.strategy == strategy]) if positions else 0
                }
                for strategy in LiquidityStrategy
            }
        }


# Global instance
liquidity_analyzer = LiquidityPoolAnalyzer()

import time
