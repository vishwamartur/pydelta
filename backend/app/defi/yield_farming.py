"""
Yield Farming Optimization Engine.
Automated yield farming strategies and reward optimization.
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

from .protocols import ProtocolInfo, ChainType
from .amm import LiquidityPool
from .liquidity import LiquidityPosition, LiquidityStrategy

import structlog
logger = structlog.get_logger(__name__)


class YieldStrategy(Enum):
    """Yield farming strategies."""
    SINGLE_ASSET = "single_asset"  # Single token staking
    LP_FARMING = "lp_farming"  # Liquidity provider farming
    VAULT_STRATEGY = "vault_strategy"  # Automated vault strategies
    LEVERAGED_FARMING = "leveraged_farming"  # Leveraged yield farming
    CROSS_CHAIN = "cross_chain"  # Cross-chain yield opportunities
    STABLE_FARMING = "stable_farming"  # Stablecoin farming
    NATIVE_STAKING = "native_staking"  # Native token staking


class RiskLevel(Enum):
    """Risk levels for yield farming."""
    LOW = "low"  # Stablecoins, established protocols
    MEDIUM = "medium"  # Blue chip tokens, proven strategies
    HIGH = "high"  # New tokens, experimental strategies
    EXTREME = "extreme"  # Highly speculative, high IL risk


@dataclass
class YieldOpportunity:
    """Yield farming opportunity."""
    opportunity_id: str
    protocol: str
    chain: ChainType
    strategy_type: YieldStrategy
    
    # Asset information
    asset_symbols: List[str]
    asset_addresses: List[str]
    
    # Yield metrics
    base_apy: float  # Base yield without rewards
    reward_apy: float  # Additional reward token APY
    total_apy: float  # Combined APY
    
    # Risk assessment
    risk_level: RiskLevel
    impermanent_loss_risk: float
    smart_contract_risk: float
    liquidity_risk: float
    
    # Pool information
    tvl_usd: float
    minimum_deposit: float
    lock_period_days: int = 0
    
    # Reward tokens
    reward_tokens: List[str] = field(default_factory=list)
    reward_token_prices: Dict[str, float] = field(default_factory=dict)
    
    # Additional metadata
    pool_address: Optional[str] = None
    vault_address: Optional[str] = None
    auto_compound: bool = False
    verified: bool = True
    
    # Performance tracking
    historical_apy: List[float] = field(default_factory=list)
    last_updated: float = 0.0
    
    @property
    def risk_adjusted_apy(self) -> float:
        """Calculate risk-adjusted APY."""
        risk_multipliers = {
            RiskLevel.LOW: 1.0,
            RiskLevel.MEDIUM: 0.8,
            RiskLevel.HIGH: 0.6,
            RiskLevel.EXTREME: 0.4
        }
        return self.total_apy * risk_multipliers.get(self.risk_level, 0.5)
    
    @property
    def sharpe_ratio(self) -> float:
        """Calculate Sharpe ratio approximation."""
        if not self.historical_apy or len(self.historical_apy) < 2:
            return 0.0
        
        mean_return = np.mean(self.historical_apy)
        volatility = np.std(self.historical_apy)
        
        if volatility > 0:
            return mean_return / volatility
        return 0.0


@dataclass
class YieldPosition:
    """Active yield farming position."""
    position_id: str
    opportunity: YieldOpportunity
    
    # Position details
    deposited_amount: float
    deposited_value_usd: float
    entry_timestamp: float
    
    # Performance tracking
    current_value_usd: float = 0.0
    rewards_earned: float = 0.0
    fees_paid: float = 0.0
    impermanent_loss: float = 0.0
    
    # Status
    is_active: bool = True
    auto_compound_enabled: bool = False
    last_compound: float = 0.0
    
    @property
    def total_return_usd(self) -> float:
        """Calculate total return in USD."""
        return self.current_value_usd + self.rewards_earned - self.deposited_value_usd - self.fees_paid
    
    @property
    def roi_percentage(self) -> float:
        """Calculate ROI percentage."""
        if self.deposited_value_usd > 0:
            return (self.total_return_usd / self.deposited_value_usd) * 100
        return 0.0
    
    @property
    def annualized_return(self) -> float:
        """Calculate annualized return."""
        days_active = (time.time() - self.entry_timestamp) / 86400
        if days_active > 0:
            return (self.roi_percentage / 100) * (365 / days_active) * 100
        return 0.0


class YieldFarmingScanner:
    """Scan and discover yield farming opportunities."""
    
    def __init__(self):
        self.opportunities: Dict[str, YieldOpportunity] = {}
        self.protocol_configs = self._initialize_protocol_configs()
    
    def _initialize_protocol_configs(self) -> Dict[str, Dict[str, Any]]:
        """Initialize known protocol configurations."""
        return {
            'pancakeswap': {
                'base_url': 'https://api.pancakeswap.info/api/v2',
                'chain': ChainType.BSC,
                'fee_rate': 0.0025,
                'risk_level': RiskLevel.MEDIUM
            },
            'uniswap_v3': {
                'base_url': 'https://api.thegraph.com/subgraphs/name/uniswap/uniswap-v3',
                'chain': ChainType.ETHEREUM,
                'fee_rate': 0.003,
                'risk_level': RiskLevel.LOW
            },
            'sushiswap': {
                'base_url': 'https://api.sushi.com',
                'chain': ChainType.ETHEREUM,
                'fee_rate': 0.003,
                'risk_level': RiskLevel.MEDIUM
            },
            'curve': {
                'base_url': 'https://api.curve.fi/api',
                'chain': ChainType.ETHEREUM,
                'fee_rate': 0.0004,
                'risk_level': RiskLevel.LOW
            },
            'yearn': {
                'base_url': 'https://api.yearn.finance/v1/chains/1/vaults/all',
                'chain': ChainType.ETHEREUM,
                'fee_rate': 0.02,  # Management fee
                'risk_level': RiskLevel.MEDIUM
            }
        }
    
    async def scan_opportunities(self, min_apy: float = 5.0, 
                               max_risk_level: RiskLevel = RiskLevel.HIGH) -> List[YieldOpportunity]:
        """Scan for yield farming opportunities."""
        opportunities = []
        
        # Scan each protocol
        for protocol_name, config in self.protocol_configs.items():
            try:
                protocol_opportunities = await self._scan_protocol(protocol_name, config)
                
                # Filter by criteria
                filtered_opportunities = [
                    opp for opp in protocol_opportunities
                    if opp.total_apy >= min_apy and 
                       self._risk_level_value(opp.risk_level) <= self._risk_level_value(max_risk_level)
                ]
                
                opportunities.extend(filtered_opportunities)
                
            except Exception as e:
                logger.error(f"Error scanning {protocol_name}: {e}")
        
        # Sort by risk-adjusted APY
        opportunities.sort(key=lambda x: x.risk_adjusted_apy, reverse=True)
        
        # Update opportunities cache
        for opp in opportunities:
            self.opportunities[opp.opportunity_id] = opp
        
        logger.info(f"Found {len(opportunities)} yield farming opportunities")
        return opportunities
    
    def _risk_level_value(self, risk_level: RiskLevel) -> int:
        """Convert risk level to numeric value."""
        return {
            RiskLevel.LOW: 1,
            RiskLevel.MEDIUM: 2,
            RiskLevel.HIGH: 3,
            RiskLevel.EXTREME: 4
        }.get(risk_level, 4)
    
    async def _scan_protocol(self, protocol_name: str, config: Dict[str, Any]) -> List[YieldOpportunity]:
        """Scan specific protocol for opportunities."""
        opportunities = []
        
        # This would integrate with actual protocol APIs
        # For now, we'll create mock opportunities
        
        if protocol_name == 'pancakeswap':
            opportunities.extend(self._create_pancakeswap_opportunities(config))
        elif protocol_name == 'yearn':
            opportunities.extend(self._create_yearn_opportunities(config))
        elif protocol_name == 'curve':
            opportunities.extend(self._create_curve_opportunities(config))
        
        return opportunities
    
    def _create_pancakeswap_opportunities(self, config: Dict[str, Any]) -> List[YieldOpportunity]:
        """Create PancakeSwap farming opportunities."""
        opportunities = []
        
        # Mock PancakeSwap farms
        farms = [
            {
                'assets': ['CAKE', 'BNB'],
                'base_apy': 15.5,
                'reward_apy': 25.3,
                'tvl': 50000000,
                'rewards': ['CAKE']
            },
            {
                'assets': ['BUSD', 'USDT'],
                'base_apy': 8.2,
                'reward_apy': 12.1,
                'tvl': 80000000,
                'rewards': ['CAKE']
            },
            {
                'assets': ['BTC', 'ETH'],
                'base_apy': 12.8,
                'reward_apy': 18.7,
                'tvl': 30000000,
                'rewards': ['CAKE']
            }
        ]
        
        for i, farm in enumerate(farms):
            opportunity = YieldOpportunity(
                opportunity_id=f"pancakeswap_farm_{i}",
                protocol="PancakeSwap",
                chain=config['chain'],
                strategy_type=YieldStrategy.LP_FARMING,
                asset_symbols=farm['assets'],
                asset_addresses=[f"0x{i:040x}" for i in range(len(farm['assets']))],
                base_apy=farm['base_apy'],
                reward_apy=farm['reward_apy'],
                total_apy=farm['base_apy'] + farm['reward_apy'],
                risk_level=config['risk_level'],
                impermanent_loss_risk=self._estimate_il_risk(farm['assets']),
                smart_contract_risk=20.0,  # Medium risk
                liquidity_risk=10.0,  # Low risk for established protocol
                tvl_usd=farm['tvl'],
                minimum_deposit=10.0,
                reward_tokens=farm['rewards'],
                auto_compound=True,
                last_updated=time.time()
            )
            opportunities.append(opportunity)
        
        return opportunities

    def _create_yearn_opportunities(self, config: Dict[str, Any]) -> List[YieldOpportunity]:
        """Create Yearn Finance vault opportunities."""
        opportunities = []

        # Mock Yearn vaults
        vaults = [
            {
                'assets': ['USDC'],
                'base_apy': 4.2,
                'reward_apy': 0.0,
                'tvl': 120000000,
                'rewards': []
            },
            {
                'assets': ['ETH'],
                'base_apy': 6.8,
                'reward_apy': 0.0,
                'tvl': 200000000,
                'rewards': []
            },
            {
                'assets': ['WBTC'],
                'base_apy': 5.5,
                'reward_apy': 0.0,
                'tvl': 80000000,
                'rewards': []
            }
        ]

        for i, vault in enumerate(vaults):
            opportunity = YieldOpportunity(
                opportunity_id=f"yearn_vault_{i}",
                protocol="Yearn Finance",
                chain=config['chain'],
                strategy_type=YieldStrategy.VAULT_STRATEGY,
                asset_symbols=vault['assets'],
                asset_addresses=[f"0x{i+100:040x}" for i in range(len(vault['assets']))],
                base_apy=vault['base_apy'],
                reward_apy=vault['reward_apy'],
                total_apy=vault['base_apy'] + vault['reward_apy'],
                risk_level=RiskLevel.LOW,
                impermanent_loss_risk=0.0,  # Single asset, no IL
                smart_contract_risk=15.0,  # Low risk, established protocol
                liquidity_risk=5.0,  # Very low risk
                tvl_usd=vault['tvl'],
                minimum_deposit=1.0,
                reward_tokens=vault['rewards'],
                auto_compound=True,
                last_updated=time.time()
            )
            opportunities.append(opportunity)

        return opportunities

    def _create_curve_opportunities(self, config: Dict[str, Any]) -> List[YieldOpportunity]:
        """Create Curve Finance pool opportunities."""
        opportunities = []

        # Mock Curve pools
        pools = [
            {
                'assets': ['USDC', 'USDT', 'DAI'],
                'base_apy': 3.5,
                'reward_apy': 8.2,
                'tvl': 300000000,
                'rewards': ['CRV', 'CVX']
            },
            {
                'assets': ['ETH', 'stETH'],
                'base_apy': 4.8,
                'reward_apy': 6.5,
                'tvl': 150000000,
                'rewards': ['CRV', 'LDO']
            }
        ]

        for i, pool in enumerate(pools):
            opportunity = YieldOpportunity(
                opportunity_id=f"curve_pool_{i}",
                protocol="Curve Finance",
                chain=config['chain'],
                strategy_type=YieldStrategy.STABLE_FARMING if 'USDC' in pool['assets'] else YieldStrategy.LP_FARMING,
                asset_symbols=pool['assets'],
                asset_addresses=[f"0x{i+200:040x}" for i in range(len(pool['assets']))],
                base_apy=pool['base_apy'],
                reward_apy=pool['reward_apy'],
                total_apy=pool['base_apy'] + pool['reward_apy'],
                risk_level=RiskLevel.LOW,
                impermanent_loss_risk=self._estimate_il_risk(pool['assets']),
                smart_contract_risk=10.0,  # Very low risk
                liquidity_risk=5.0,  # Very low risk
                tvl_usd=pool['tvl'],
                minimum_deposit=10.0,
                reward_tokens=pool['rewards'],
                auto_compound=False,
                last_updated=time.time()
            )
            opportunities.append(opportunity)

        return opportunities

    def _estimate_il_risk(self, assets: List[str]) -> float:
        """Estimate impermanent loss risk based on asset types."""
        stablecoins = {'USDC', 'USDT', 'DAI', 'BUSD', 'FRAX'}

        # All stablecoins = very low IL risk
        if all(asset in stablecoins for asset in assets):
            return 2.0

        # Mixed stable/volatile = medium IL risk
        if any(asset in stablecoins for asset in assets):
            return 15.0

        # All volatile = high IL risk
        return 35.0


class YieldOptimizer:
    """Optimize yield farming strategies."""

    def __init__(self):
        self.scanner = YieldFarmingScanner()

    def find_optimal_allocation(self, total_capital_usd: float,
                              risk_tolerance: float = 0.5,
                              opportunities: List[YieldOpportunity] = None) -> Dict[str, Any]:
        """Find optimal capital allocation across yield opportunities."""
        if not opportunities:
            # Use cached opportunities
            opportunities = list(self.scanner.opportunities.values())

        if not opportunities:
            return {'error': 'No opportunities available'}

        # Filter by risk tolerance
        max_risk_level = self._risk_tolerance_to_level(risk_tolerance)
        filtered_opportunities = [
            opp for opp in opportunities
            if self.scanner._risk_level_value(opp.risk_level) <= self.scanner._risk_level_value(max_risk_level)
        ]

        if not filtered_opportunities:
            return {'error': 'No opportunities match risk tolerance'}

        # Calculate optimal weights using simplified Markowitz optimization
        weights = self._calculate_optimal_weights(filtered_opportunities, risk_tolerance)

        # Create allocation plan
        allocation_plan = []
        total_expected_return = 0.0
        total_risk_score = 0.0

        for i, opportunity in enumerate(filtered_opportunities):
            if weights[i] > 0.01:  # Only include allocations > 1%
                allocation_amount = total_capital_usd * weights[i]

                allocation_plan.append({
                    'opportunity_id': opportunity.opportunity_id,
                    'protocol': opportunity.protocol,
                    'strategy': opportunity.strategy_type.value,
                    'assets': opportunity.asset_symbols,
                    'allocation_usd': allocation_amount,
                    'allocation_percentage': weights[i] * 100,
                    'expected_apy': opportunity.risk_adjusted_apy,
                    'risk_level': opportunity.risk_level.value,
                    'minimum_deposit': opportunity.minimum_deposit
                })

                total_expected_return += opportunity.risk_adjusted_apy * weights[i]
                total_risk_score += self.scanner._risk_level_value(opportunity.risk_level) * weights[i]

        return {
            'total_capital_usd': total_capital_usd,
            'risk_tolerance': risk_tolerance,
            'allocation_plan': allocation_plan,
            'portfolio_metrics': {
                'expected_apy': total_expected_return,
                'weighted_risk_score': total_risk_score,
                'diversification_score': len(allocation_plan),
                'total_allocated': sum(plan['allocation_usd'] for plan in allocation_plan)
            }
        }

    def _risk_tolerance_to_level(self, risk_tolerance: float) -> RiskLevel:
        """Convert risk tolerance to risk level."""
        if risk_tolerance <= 0.25:
            return RiskLevel.LOW
        elif risk_tolerance <= 0.5:
            return RiskLevel.MEDIUM
        elif risk_tolerance <= 0.75:
            return RiskLevel.HIGH
        else:
            return RiskLevel.EXTREME

    def _calculate_optimal_weights(self, opportunities: List[YieldOpportunity],
                                 risk_tolerance: float) -> List[float]:
        """Calculate optimal portfolio weights."""
        n = len(opportunities)
        if n == 0:
            return []

        # Simple equal-weight with risk adjustment
        base_weight = 1.0 / n
        weights = []

        for opportunity in opportunities:
            # Adjust weight based on risk-adjusted return
            risk_adj_return = opportunity.risk_adjusted_apy

            # Higher return = higher weight
            return_multiplier = max(0.5, min(2.0, risk_adj_return / 10.0))

            # Risk tolerance adjustment
            risk_value = self.scanner._risk_level_value(opportunity.risk_level)
            risk_multiplier = max(0.1, 2.0 - (risk_value * (1 - risk_tolerance)))

            adjusted_weight = base_weight * return_multiplier * risk_multiplier
            weights.append(adjusted_weight)

        # Normalize weights to sum to 1
        total_weight = sum(weights)
        if total_weight > 0:
            weights = [w / total_weight for w in weights]
        else:
            weights = [1.0 / n] * n

        return weights


class YieldFarmingOptimizer:
    """Main yield farming optimization engine."""

    def __init__(self):
        self.scanner = YieldFarmingScanner()
        self.optimizer = YieldOptimizer()
        self.positions: Dict[str, YieldPosition] = {}

    async def discover_opportunities(self, filters: Dict[str, Any] = None) -> List[YieldOpportunity]:
        """Discover yield farming opportunities."""
        if filters is None:
            filters = {}

        min_apy = filters.get('min_apy', 5.0)
        max_risk = filters.get('max_risk_level', RiskLevel.HIGH)

        opportunities = await self.scanner.scan_opportunities(min_apy, max_risk)

        # Additional filtering
        if 'chains' in filters:
            opportunities = [opp for opp in opportunities if opp.chain in filters['chains']]

        if 'protocols' in filters:
            opportunities = [opp for opp in opportunities if opp.protocol in filters['protocols']]

        if 'strategy_types' in filters:
            opportunities = [opp for opp in opportunities if opp.strategy_type in filters['strategy_types']]

        return opportunities

    def create_yield_position(self, opportunity_id: str, amount_usd: float) -> Optional[YieldPosition]:
        """Create a new yield farming position."""
        opportunity = self.scanner.opportunities.get(opportunity_id)
        if not opportunity:
            logger.error(f"Opportunity {opportunity_id} not found")
            return None

        if amount_usd < opportunity.minimum_deposit:
            logger.error(f"Amount {amount_usd} below minimum deposit {opportunity.minimum_deposit}")
            return None

        import uuid
        position_id = f"yield_{uuid.uuid4().hex[:8]}"

        position = YieldPosition(
            position_id=position_id,
            opportunity=opportunity,
            deposited_amount=amount_usd,  # Simplified - would need token conversion
            deposited_value_usd=amount_usd,
            entry_timestamp=time.time(),
            current_value_usd=amount_usd,
            auto_compound_enabled=opportunity.auto_compound
        )

        self.positions[position_id] = position
        logger.info(f"Created yield position {position_id} in {opportunity.protocol}")

        return position

    def update_position_performance(self, position_id: str) -> Optional[YieldPosition]:
        """Update position performance metrics."""
        position = self.positions.get(position_id)
        if not position:
            return None

        # Calculate time-based returns
        days_active = (time.time() - position.entry_timestamp) / 86400

        # Estimate current value based on APY
        daily_rate = position.opportunity.total_apy / 365 / 100
        compound_factor = (1 + daily_rate) ** days_active

        position.current_value_usd = position.deposited_value_usd * compound_factor

        # Calculate rewards earned
        position.rewards_earned = position.current_value_usd - position.deposited_value_usd

        return position

    def get_portfolio_summary(self) -> Dict[str, Any]:
        """Get yield farming portfolio summary."""
        if not self.positions:
            return {'total_positions': 0}

        active_positions = [p for p in self.positions.values() if p.is_active]

        # Update all positions
        for position in active_positions:
            self.update_position_performance(position.position_id)

        total_deposited = sum(p.deposited_value_usd for p in active_positions)
        total_current = sum(p.current_value_usd for p in active_positions)
        total_rewards = sum(p.rewards_earned for p in active_positions)

        # Group by strategy
        by_strategy = defaultdict(list)
        for position in active_positions:
            by_strategy[position.opportunity.strategy_type.value].append(position)

        # Group by protocol
        by_protocol = defaultdict(list)
        for position in active_positions:
            by_protocol[position.opportunity.protocol].append(position)

        return {
            'total_positions': len(self.positions),
            'active_positions': len(active_positions),
            'total_deposited_usd': total_deposited,
            'total_current_value_usd': total_current,
            'total_rewards_earned': total_rewards,
            'total_pnl_usd': total_current - total_deposited,
            'portfolio_roi': ((total_current - total_deposited) / total_deposited * 100) if total_deposited > 0 else 0,
            'positions_by_strategy': {
                strategy: {
                    'count': len(positions),
                    'total_value': sum(p.current_value_usd for p in positions),
                    'avg_apy': np.mean([p.opportunity.total_apy for p in positions])
                }
                for strategy, positions in by_strategy.items()
            },
            'positions_by_protocol': {
                protocol: {
                    'count': len(positions),
                    'total_value': sum(p.current_value_usd for p in positions)
                }
                for protocol, positions in by_protocol.items()
            }
        }

    def generate_yield_report(self) -> Dict[str, Any]:
        """Generate comprehensive yield farming report."""
        portfolio_summary = self.get_portfolio_summary()

        if portfolio_summary['total_positions'] == 0:
            return {'error': 'No positions to report'}

        active_positions = [p for p in self.positions.values() if p.is_active]

        # Best and worst performers
        best_performer = max(active_positions, key=lambda p: p.roi_percentage) if active_positions else None
        worst_performer = min(active_positions, key=lambda p: p.roi_percentage) if active_positions else None

        # Risk analysis
        risk_distribution = defaultdict(int)
        for position in active_positions:
            risk_distribution[position.opportunity.risk_level.value] += 1

        return {
            'report_timestamp': time.time(),
            'portfolio_summary': portfolio_summary,
            'performance_analysis': {
                'best_performer': {
                    'position_id': best_performer.position_id,
                    'protocol': best_performer.opportunity.protocol,
                    'roi_percentage': best_performer.roi_percentage,
                    'annualized_return': best_performer.annualized_return
                } if best_performer else None,
                'worst_performer': {
                    'position_id': worst_performer.position_id,
                    'protocol': worst_performer.opportunity.protocol,
                    'roi_percentage': worst_performer.roi_percentage,
                    'annualized_return': worst_performer.annualized_return
                } if worst_performer else None
            },
            'risk_analysis': {
                'risk_distribution': dict(risk_distribution),
                'average_risk_score': np.mean([
                    self.scanner._risk_level_value(p.opportunity.risk_level)
                    for p in active_positions
                ]) if active_positions else 0
            },
            'recommendations': self._generate_recommendations(active_positions)
        }

    def _generate_recommendations(self, positions: List[YieldPosition]) -> List[str]:
        """Generate portfolio recommendations."""
        recommendations = []

        if not positions:
            return ["Consider starting with low-risk stablecoin farming"]

        # Analyze risk distribution
        risk_counts = defaultdict(int)
        for position in positions:
            risk_counts[position.opportunity.risk_level] += 1

        total_positions = len(positions)
        high_risk_ratio = (risk_counts[RiskLevel.HIGH] + risk_counts[RiskLevel.EXTREME]) / total_positions

        if high_risk_ratio > 0.5:
            recommendations.append("Consider reducing high-risk positions for better risk management")

        # Analyze diversification
        protocols = set(p.opportunity.protocol for p in positions)
        if len(protocols) < 3:
            recommendations.append("Consider diversifying across more protocols to reduce smart contract risk")

        # Analyze performance
        avg_roi = np.mean([p.roi_percentage for p in positions])
        if avg_roi < 5:
            recommendations.append("Consider exploring higher-yield opportunities or optimizing current positions")

        # Auto-compound analysis
        non_compound_positions = [p for p in positions if not p.auto_compound_enabled and p.opportunity.auto_compound]
        if non_compound_positions:
            recommendations.append(f"Enable auto-compounding for {len(non_compound_positions)} positions to maximize returns")

        return recommendations


# Global instance
yield_farming_optimizer = YieldFarmingOptimizer()
