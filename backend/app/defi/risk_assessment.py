"""
DeFi Risk Assessment Engine.
Comprehensive risk analysis for DeFi protocols and strategies.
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
from .yield_farming import YieldOpportunity, RiskLevel

import structlog
logger = structlog.get_logger(__name__)


class RiskCategory(Enum):
    """Risk categories for DeFi assessment."""
    SMART_CONTRACT = "smart_contract"
    LIQUIDITY = "liquidity"
    MARKET = "market"
    OPERATIONAL = "operational"
    REGULATORY = "regulatory"
    TECHNICAL = "technical"
    COUNTERPARTY = "counterparty"


@dataclass
class RiskFactor:
    """Individual risk factor."""
    factor_id: str
    category: RiskCategory
    name: str
    description: str
    
    # Risk metrics
    probability: float  # 0-1 probability of occurrence
    impact: float  # 0-100 impact severity
    risk_score: float  # Combined risk score
    
    # Mitigation
    mitigation_strategies: List[str] = field(default_factory=list)
    is_mitigatable: bool = True
    
    # Metadata
    last_assessed: float = 0.0
    confidence_level: float = 0.8  # 0-1 confidence in assessment


@dataclass
class ProtocolRiskAssessment:
    """Comprehensive protocol risk assessment."""
    protocol_name: str
    chain: ChainType
    assessment_timestamp: float
    
    # Overall risk metrics
    overall_risk_score: float  # 0-100
    risk_level: RiskLevel
    
    # Category-specific risks
    smart_contract_risk: float
    liquidity_risk: float
    market_risk: float
    operational_risk: float
    regulatory_risk: float
    technical_risk: float
    counterparty_risk: float
    
    # Risk factors
    risk_factors: List[RiskFactor] = field(default_factory=list)
    
    # Protocol metrics
    tvl_usd: float = 0.0
    age_days: int = 0
    audit_count: int = 0
    bug_bounty_amount: float = 0.0
    governance_token_distribution: float = 0.0
    
    # Historical data
    exploit_history: List[Dict[str, Any]] = field(default_factory=list)
    downtime_history: List[Dict[str, Any]] = field(default_factory=list)
    
    @property
    def risk_grade(self) -> str:
        """Get letter grade for risk level."""
        if self.overall_risk_score <= 20:
            return "A"
        elif self.overall_risk_score <= 40:
            return "B"
        elif self.overall_risk_score <= 60:
            return "C"
        elif self.overall_risk_score <= 80:
            return "D"
        else:
            return "F"


class SmartContractRiskAnalyzer:
    """Analyze smart contract risks."""
    
    def assess_contract_risk(self, protocol: ProtocolInfo, 
                           contract_data: Dict[str, Any] = None) -> Tuple[float, List[RiskFactor]]:
        """Assess smart contract risk for protocol."""
        risk_factors = []
        
        # Audit risk
        audit_score = self._assess_audit_risk(protocol, contract_data)
        risk_factors.append(RiskFactor(
            factor_id="audit_risk",
            category=RiskCategory.SMART_CONTRACT,
            name="Audit Risk",
            description="Risk from insufficient or poor quality audits",
            probability=0.3,
            impact=audit_score,
            risk_score=0.3 * audit_score,
            mitigation_strategies=["Multiple audits", "Bug bounty programs", "Formal verification"]
        ))
        
        # Code complexity risk
        complexity_score = self._assess_complexity_risk(protocol, contract_data)
        risk_factors.append(RiskFactor(
            factor_id="complexity_risk",
            category=RiskCategory.SMART_CONTRACT,
            name="Code Complexity Risk",
            description="Risk from complex smart contract logic",
            probability=0.2,
            impact=complexity_score,
            risk_score=0.2 * complexity_score,
            mitigation_strategies=["Code simplification", "Modular design", "Extensive testing"]
        ))
        
        # Upgrade risk
        upgrade_score = self._assess_upgrade_risk(protocol, contract_data)
        risk_factors.append(RiskFactor(
            factor_id="upgrade_risk",
            category=RiskCategory.SMART_CONTRACT,
            name="Upgrade Risk",
            description="Risk from contract upgradeability mechanisms",
            probability=0.15,
            impact=upgrade_score,
            risk_score=0.15 * upgrade_score,
            mitigation_strategies=["Timelock delays", "Multi-sig governance", "Immutable contracts"]
        ))
        
        # Calculate overall smart contract risk
        overall_risk = np.mean([factor.risk_score for factor in risk_factors])
        
        return overall_risk, risk_factors
    
    def _assess_audit_risk(self, protocol: ProtocolInfo, contract_data: Dict[str, Any]) -> float:
        """Assess audit-related risks."""
        # Mock audit assessment - in practice would check actual audit reports
        base_risk = 70.0  # High risk without audits
        
        # Reduce risk based on known audits
        known_audited_protocols = {
            'uniswap', 'aave', 'compound', 'curve', 'yearn', 'sushiswap'
        }
        
        if protocol.name.lower() in known_audited_protocols:
            base_risk *= 0.3  # 70% risk reduction for well-audited protocols
        
        return min(base_risk, 100.0)
    
    def _assess_complexity_risk(self, protocol: ProtocolInfo, contract_data: Dict[str, Any]) -> float:
        """Assess code complexity risks."""
        # Simplified complexity assessment
        complexity_factors = {
            'amm': 30.0,  # AMMs are relatively simple
            'lending': 50.0,  # Lending protocols are more complex
            'yield_farming': 40.0,  # Yield farming has medium complexity
            'derivatives': 80.0,  # Derivatives are highly complex
            'insurance': 60.0  # Insurance protocols are complex
        }
        
        return complexity_factors.get(protocol.protocol_type.value, 50.0)
    
    def _assess_upgrade_risk(self, protocol: ProtocolInfo, contract_data: Dict[str, Any]) -> float:
        """Assess upgrade mechanism risks."""
        # Simplified upgrade risk assessment
        # In practice, would analyze actual governance and upgrade mechanisms
        
        established_protocols = {
            'uniswap', 'aave', 'compound', 'curve'
        }
        
        if protocol.name.lower() in established_protocols:
            return 20.0  # Lower upgrade risk for established protocols
        else:
            return 50.0  # Higher risk for newer protocols


class LiquidityRiskAnalyzer:
    """Analyze liquidity-related risks."""
    
    def assess_liquidity_risk(self, pool: LiquidityPool) -> Tuple[float, List[RiskFactor]]:
        """Assess liquidity risk for a pool."""
        risk_factors = []
        
        # TVL concentration risk
        concentration_score = self._assess_tvl_concentration(pool)
        risk_factors.append(RiskFactor(
            factor_id="tvl_concentration",
            category=RiskCategory.LIQUIDITY,
            name="TVL Concentration Risk",
            description="Risk from concentrated liquidity",
            probability=0.4,
            impact=concentration_score,
            risk_score=0.4 * concentration_score,
            mitigation_strategies=["Diversified liquidity", "Incentive programs"]
        ))
        
        # Volume/TVL ratio risk
        volume_ratio_score = self._assess_volume_ratio_risk(pool)
        risk_factors.append(RiskFactor(
            factor_id="volume_ratio_risk",
            category=RiskCategory.LIQUIDITY,
            name="Volume/TVL Ratio Risk",
            description="Risk from low trading volume relative to TVL",
            probability=0.3,
            impact=volume_ratio_score,
            risk_score=0.3 * volume_ratio_score,
            mitigation_strategies=["Market making", "Trading incentives"]
        ))
        
        # Impermanent loss risk
        il_score = self._assess_impermanent_loss_risk(pool)
        risk_factors.append(RiskFactor(
            factor_id="impermanent_loss",
            category=RiskCategory.LIQUIDITY,
            name="Impermanent Loss Risk",
            description="Risk from price divergence between paired assets",
            probability=0.6,
            impact=il_score,
            risk_score=0.6 * il_score,
            mitigation_strategies=["Stable pairs", "Hedging strategies", "IL protection"]
        ))
        
        # Calculate overall liquidity risk
        overall_risk = np.mean([factor.risk_score for factor in risk_factors])
        
        return overall_risk, risk_factors
    
    def _assess_tvl_concentration(self, pool: LiquidityPool) -> float:
        """Assess TVL concentration risk."""
        # Higher TVL generally means lower risk, but with diminishing returns
        if pool.tvl_usd >= 100000000:  # $100M+
            return 10.0
        elif pool.tvl_usd >= 10000000:  # $10M+
            return 25.0
        elif pool.tvl_usd >= 1000000:  # $1M+
            return 50.0
        else:
            return 80.0
    
    def _assess_volume_ratio_risk(self, pool: LiquidityPool) -> float:
        """Assess volume to TVL ratio risk."""
        if pool.tvl_usd <= 0:
            return 100.0
        
        volume_ratio = pool.volume_24h / pool.tvl_usd
        
        if volume_ratio >= 1.0:  # High volume
            return 10.0
        elif volume_ratio >= 0.1:  # Medium volume
            return 30.0
        elif volume_ratio >= 0.01:  # Low volume
            return 60.0
        else:  # Very low volume
            return 90.0
    
    def _assess_impermanent_loss_risk(self, pool: LiquidityPool) -> float:
        """Assess impermanent loss risk."""
        # Check if assets are stablecoins
        stablecoins = {'USDC', 'USDT', 'DAI', 'BUSD', 'FRAX'}
        
        token0_stable = pool.token0_symbol in stablecoins
        token1_stable = pool.token1_symbol in stablecoins
        
        if token0_stable and token1_stable:
            return 5.0  # Very low IL risk for stable pairs
        elif token0_stable or token1_stable:
            return 40.0  # Medium IL risk for stable/volatile pairs
        else:
            return 70.0  # High IL risk for volatile pairs


class MarketRiskAnalyzer:
    """Analyze market-related risks."""
    
    def assess_market_risk(self, asset_symbols: List[str], 
                          price_history: Dict[str, List[float]] = None) -> Tuple[float, List[RiskFactor]]:
        """Assess market risk for assets."""
        risk_factors = []
        
        # Volatility risk
        volatility_score = self._assess_volatility_risk(asset_symbols, price_history)
        risk_factors.append(RiskFactor(
            factor_id="volatility_risk",
            category=RiskCategory.MARKET,
            name="Price Volatility Risk",
            description="Risk from high price volatility",
            probability=0.8,
            impact=volatility_score,
            risk_score=0.8 * volatility_score,
            mitigation_strategies=["Diversification", "Hedging", "Stop losses"]
        ))
        
        # Correlation risk
        correlation_score = self._assess_correlation_risk(asset_symbols, price_history)
        risk_factors.append(RiskFactor(
            factor_id="correlation_risk",
            category=RiskCategory.MARKET,
            name="Asset Correlation Risk",
            description="Risk from high correlation between assets",
            probability=0.5,
            impact=correlation_score,
            risk_score=0.5 * correlation_score,
            mitigation_strategies=["Uncorrelated assets", "Cross-chain diversification"]
        ))
        
        # Market cap risk
        market_cap_score = self._assess_market_cap_risk(asset_symbols)
        risk_factors.append(RiskFactor(
            factor_id="market_cap_risk",
            category=RiskCategory.MARKET,
            name="Market Cap Risk",
            description="Risk from low market capitalization",
            probability=0.3,
            impact=market_cap_score,
            risk_score=0.3 * market_cap_score,
            mitigation_strategies=["Large cap assets", "Established tokens"]
        ))
        
        # Calculate overall market risk
        overall_risk = np.mean([factor.risk_score for factor in risk_factors])
        
        return overall_risk, risk_factors
    
    def _assess_volatility_risk(self, asset_symbols: List[str], 
                              price_history: Dict[str, List[float]]) -> float:
        """Assess volatility risk."""
        if not price_history:
            # Default volatility estimates
            low_vol_assets = {'USDC', 'USDT', 'DAI', 'BUSD'}
            medium_vol_assets = {'ETH', 'BTC', 'BNB'}
            
            avg_volatility = 0
            for asset in asset_symbols:
                if asset in low_vol_assets:
                    avg_volatility += 10
                elif asset in medium_vol_assets:
                    avg_volatility += 50
                else:
                    avg_volatility += 80
            
            return avg_volatility / len(asset_symbols) if asset_symbols else 50
        
        # Calculate actual volatility from price history
        volatilities = []
        for asset in asset_symbols:
            if asset in price_history and len(price_history[asset]) > 1:
                prices = price_history[asset]
                returns = np.diff(np.log(prices))
                volatility = np.std(returns) * np.sqrt(365) * 100  # Annualized volatility %
                volatilities.append(min(volatility, 100))
        
        return np.mean(volatilities) if volatilities else 50.0
    
    def _assess_correlation_risk(self, asset_symbols: List[str], 
                               price_history: Dict[str, List[float]]) -> float:
        """Assess correlation risk between assets."""
        if len(asset_symbols) < 2:
            return 0.0  # No correlation risk for single asset
        
        # Simplified correlation assessment
        stablecoins = {'USDC', 'USDT', 'DAI', 'BUSD'}
        major_cryptos = {'BTC', 'ETH'}
        
        stable_count = sum(1 for asset in asset_symbols if asset in stablecoins)
        major_count = sum(1 for asset in asset_symbols if asset in major_cryptos)
        
        # High correlation if mostly stablecoins or major cryptos
        if stable_count >= len(asset_symbols) * 0.8:
            return 20.0  # Low risk - stablecoins are stable
        elif major_count >= len(asset_symbols) * 0.8:
            return 70.0  # High risk - major cryptos are correlated
        else:
            return 40.0  # Medium risk - mixed assets
    
    def _assess_market_cap_risk(self, asset_symbols: List[str]) -> float:
        """Assess market cap risk."""
        # Simplified market cap assessment
        large_cap = {'BTC', 'ETH', 'USDC', 'USDT', 'BNB'}
        medium_cap = {'ADA', 'SOL', 'MATIC', 'AVAX', 'DOT'}
        
        risk_scores = []
        for asset in asset_symbols:
            if asset in large_cap:
                risk_scores.append(10.0)
            elif asset in medium_cap:
                risk_scores.append(40.0)
            else:
                risk_scores.append(80.0)  # Small cap or unknown
        
        return np.mean(risk_scores) if risk_scores else 50.0


class DeFiRiskAssessment:
    """Main DeFi risk assessment engine."""
    
    def __init__(self):
        self.smart_contract_analyzer = SmartContractRiskAnalyzer()
        self.liquidity_analyzer = LiquidityRiskAnalyzer()
        self.market_analyzer = MarketRiskAnalyzer()
        self.assessments: Dict[str, ProtocolRiskAssessment] = {}
    
    def assess_protocol_risk(self, protocol: ProtocolInfo, 
                           pools: List[LiquidityPool] = None,
                           additional_data: Dict[str, Any] = None) -> ProtocolRiskAssessment:
        """Perform comprehensive protocol risk assessment."""
        if additional_data is None:
            additional_data = {}
        
        # Smart contract risk
        sc_risk, sc_factors = self.smart_contract_analyzer.assess_contract_risk(protocol, additional_data)
        
        # Liquidity risk (if pools provided)
        liquidity_risk = 0.0
        liquidity_factors = []
        if pools:
            protocol_pools = [p for p in pools if p.protocol.lower() == protocol.name.lower()]
            if protocol_pools:
                pool_risks = []
                for pool in protocol_pools:
                    pool_risk, pool_factors = self.liquidity_analyzer.assess_liquidity_risk(pool)
                    pool_risks.append(pool_risk)
                    liquidity_factors.extend(pool_factors)
                liquidity_risk = np.mean(pool_risks)
        
        # Market risk
        asset_symbols = additional_data.get('asset_symbols', [])
        price_history = additional_data.get('price_history', {})
        market_risk, market_factors = self.market_analyzer.assess_market_risk(asset_symbols, price_history)
        
        # Operational risk (simplified)
        operational_risk = self._assess_operational_risk(protocol, additional_data)
        
        # Regulatory risk (simplified)
        regulatory_risk = self._assess_regulatory_risk(protocol, additional_data)
        
        # Technical risk (simplified)
        technical_risk = self._assess_technical_risk(protocol, additional_data)
        
        # Counterparty risk (simplified)
        counterparty_risk = self._assess_counterparty_risk(protocol, additional_data)
        
        # Calculate overall risk score
        risk_components = [
            sc_risk * 0.25,  # 25% weight
            liquidity_risk * 0.20,  # 20% weight
            market_risk * 0.20,  # 20% weight
            operational_risk * 0.15,  # 15% weight
            regulatory_risk * 0.10,  # 10% weight
            technical_risk * 0.05,  # 5% weight
            counterparty_risk * 0.05  # 5% weight
        ]
        
        overall_risk = sum(risk_components)
        
        # Determine risk level
        if overall_risk <= 25:
            risk_level = RiskLevel.LOW
        elif overall_risk <= 50:
            risk_level = RiskLevel.MEDIUM
        elif overall_risk <= 75:
            risk_level = RiskLevel.HIGH
        else:
            risk_level = RiskLevel.EXTREME
        
        # Combine all risk factors
        all_factors = sc_factors + liquidity_factors + market_factors
        
        assessment = ProtocolRiskAssessment(
            protocol_name=protocol.name,
            chain=protocol.chain,
            assessment_timestamp=time.time(),
            overall_risk_score=overall_risk,
            risk_level=risk_level,
            smart_contract_risk=sc_risk,
            liquidity_risk=liquidity_risk,
            market_risk=market_risk,
            operational_risk=operational_risk,
            regulatory_risk=regulatory_risk,
            technical_risk=technical_risk,
            counterparty_risk=counterparty_risk,
            risk_factors=all_factors,
            tvl_usd=protocol.tvl,
            age_days=additional_data.get('age_days', 0),
            audit_count=additional_data.get('audit_count', 0),
            bug_bounty_amount=additional_data.get('bug_bounty_amount', 0.0)
        )
        
        # Cache assessment
        self.assessments[protocol.name] = assessment
        
        logger.info(f"Risk assessment completed for {protocol.name}: {risk_level.value} risk ({overall_risk:.1f}/100)")
        
        return assessment
    
    def _assess_operational_risk(self, protocol: ProtocolInfo, data: Dict[str, Any]) -> float:
        """Assess operational risk."""
        # Simplified operational risk based on protocol maturity
        age_days = data.get('age_days', 0)
        
        if age_days >= 1095:  # 3+ years
            return 20.0
        elif age_days >= 365:  # 1+ years
            return 40.0
        elif age_days >= 180:  # 6+ months
            return 60.0
        else:
            return 80.0
    
    def _assess_regulatory_risk(self, protocol: ProtocolInfo, data: Dict[str, Any]) -> float:
        """Assess regulatory risk."""
        # Simplified regulatory risk based on protocol type and chain
        high_risk_types = {'derivatives', 'lending'}
        medium_risk_chains = {ChainType.ETHEREUM, ChainType.BSC}
        
        base_risk = 30.0
        
        if protocol.protocol_type.value in high_risk_types:
            base_risk += 20.0
        
        if protocol.chain in medium_risk_chains:
            base_risk += 10.0
        
        return min(base_risk, 100.0)
    
    def _assess_technical_risk(self, protocol: ProtocolInfo, data: Dict[str, Any]) -> float:
        """Assess technical risk."""
        # Simplified technical risk based on chain
        chain_risks = {
            ChainType.ETHEREUM: 20.0,  # Most mature
            ChainType.BSC: 30.0,
            ChainType.POLYGON: 35.0,
            ChainType.ARBITRUM: 40.0,
            ChainType.OPTIMISM: 40.0,
            ChainType.AVALANCHE: 45.0,
            ChainType.FANTOM: 50.0,
            ChainType.SOLANA: 55.0
        }
        
        return chain_risks.get(protocol.chain, 50.0)
    
    def _assess_counterparty_risk(self, protocol: ProtocolInfo, data: Dict[str, Any]) -> float:
        """Assess counterparty risk."""
        # Simplified counterparty risk
        decentralized_protocols = {'uniswap', 'sushiswap', 'curve', 'compound'}
        
        if protocol.name.lower() in decentralized_protocols:
            return 20.0  # Lower counterparty risk for decentralized protocols
        else:
            return 50.0  # Higher risk for centralized or newer protocols
    
    def compare_protocol_risks(self, protocol_names: List[str]) -> Dict[str, Any]:
        """Compare risk assessments across protocols."""
        assessments = []
        for name in protocol_names:
            if name in self.assessments:
                assessments.append(self.assessments[name])
        
        if not assessments:
            return {'error': 'No assessments found for provided protocols'}
        
        # Sort by overall risk score
        assessments.sort(key=lambda x: x.overall_risk_score)
        
        return {
            'protocols_compared': len(assessments),
            'lowest_risk': {
                'protocol': assessments[0].protocol_name,
                'risk_score': assessments[0].overall_risk_score,
                'risk_level': assessments[0].risk_level.value,
                'risk_grade': assessments[0].risk_grade
            },
            'highest_risk': {
                'protocol': assessments[-1].protocol_name,
                'risk_score': assessments[-1].overall_risk_score,
                'risk_level': assessments[-1].risk_level.value,
                'risk_grade': assessments[-1].risk_grade
            },
            'average_risk_score': np.mean([a.overall_risk_score for a in assessments]),
            'risk_distribution': {
                level.value: len([a for a in assessments if a.risk_level == level])
                for level in RiskLevel
            },
            'detailed_comparison': [
                {
                    'protocol': a.protocol_name,
                    'overall_risk': a.overall_risk_score,
                    'risk_level': a.risk_level.value,
                    'smart_contract_risk': a.smart_contract_risk,
                    'liquidity_risk': a.liquidity_risk,
                    'market_risk': a.market_risk
                }
                for a in assessments
            ]
        }
    
    def get_risk_summary(self) -> Dict[str, Any]:
        """Get summary of all risk assessments."""
        if not self.assessments:
            return {'total_assessments': 0}
        
        assessments = list(self.assessments.values())
        
        return {
            'total_assessments': len(assessments),
            'average_risk_score': np.mean([a.overall_risk_score for a in assessments]),
            'risk_level_distribution': {
                level.value: len([a for a in assessments if a.risk_level == level])
                for level in RiskLevel
            },
            'highest_risk_categories': {
                'smart_contract': np.mean([a.smart_contract_risk for a in assessments]),
                'liquidity': np.mean([a.liquidity_risk for a in assessments]),
                'market': np.mean([a.market_risk for a in assessments]),
                'operational': np.mean([a.operational_risk for a in assessments])
            },
            'protocols_by_risk_grade': {
                grade: len([a for a in assessments if a.risk_grade == grade])
                for grade in ['A', 'B', 'C', 'D', 'F']
            }
        }


# Global instance
defi_risk_assessment = DeFiRiskAssessment()
