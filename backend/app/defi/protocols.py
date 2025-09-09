"""
DeFi Protocol Management and Integration.
Support for major DeFi protocols and their APIs.
"""
import asyncio
import time
import aiohttp
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


class ProtocolType(Enum):
    """DeFi protocol types."""
    AMM = "amm"  # Automated Market Maker
    LENDING = "lending"
    YIELD_FARMING = "yield_farming"
    DERIVATIVES = "derivatives"
    INSURANCE = "insurance"
    BRIDGE = "bridge"


class ChainType(Enum):
    """Blockchain network types."""
    ETHEREUM = "ethereum"
    BSC = "bsc"
    POLYGON = "polygon"
    ARBITRUM = "arbitrum"
    OPTIMISM = "optimism"
    AVALANCHE = "avalanche"
    FANTOM = "fantom"
    SOLANA = "solana"


@dataclass
class ProtocolInfo:
    """DeFi protocol information."""
    name: str
    protocol_type: ProtocolType
    chain: ChainType
    tvl: float = 0.0  # Total Value Locked
    apy: float = 0.0  # Annual Percentage Yield
    fees: float = 0.0  # Protocol fees
    risk_score: float = 0.0  # Risk assessment score
    api_endpoint: Optional[str] = None
    contract_address: Optional[str] = None
    is_active: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TokenInfo:
    """Token information."""
    symbol: str
    address: str
    chain: ChainType
    decimals: int = 18
    price_usd: float = 0.0
    market_cap: float = 0.0
    volume_24h: float = 0.0
    liquidity: float = 0.0
    is_stable: bool = False


class DeFiDataProvider:
    """Base class for DeFi data providers."""
    
    def __init__(self, name: str, base_url: str, api_key: Optional[str] = None):
        self.name = name
        self.base_url = base_url
        self.api_key = api_key
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    
    async def get_data(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get data from API endpoint."""
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        headers = {}
        
        if self.api_key:
            headers['Authorization'] = f'Bearer {self.api_key}'
        
        try:
            async with self.session.get(url, params=params, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.error(f"API request failed: {response.status} - {await response.text()}")
                    return {}
        except Exception as e:
            logger.error(f"Error fetching data from {url}: {e}")
            return {}


class DeFiLlamaProvider(DeFiDataProvider):
    """DeFiLlama data provider."""
    
    def __init__(self):
        super().__init__("DeFiLlama", "https://api.llama.fi")
    
    async def get_protocols(self) -> List[Dict[str, Any]]:
        """Get all DeFi protocols."""
        return await self.get_data("protocols")
    
    async def get_protocol_tvl(self, protocol_slug: str) -> Dict[str, Any]:
        """Get protocol TVL history."""
        return await self.get_data(f"protocol/{protocol_slug}")
    
    async def get_chain_tvl(self, chain: str) -> Dict[str, Any]:
        """Get chain TVL data."""
        return await self.get_data(f"v2/historicalChainTvl/{chain}")
    
    async def get_yields(self) -> List[Dict[str, Any]]:
        """Get yield farming opportunities."""
        return await self.get_data("yields")
    
    async def get_pools(self) -> List[Dict[str, Any]]:
        """Get liquidity pools."""
        return await self.get_data("yields/pools")


class CoinGeckoProvider(DeFiDataProvider):
    """CoinGecko data provider."""
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__("CoinGecko", "https://api.coingecko.com/api/v3", api_key)
    
    async def get_token_price(self, token_ids: List[str], vs_currencies: List[str] = None) -> Dict[str, Any]:
        """Get token prices."""
        if vs_currencies is None:
            vs_currencies = ['usd']
        
        params = {
            'ids': ','.join(token_ids),
            'vs_currencies': ','.join(vs_currencies),
            'include_market_cap': 'true',
            'include_24hr_vol': 'true',
            'include_24hr_change': 'true'
        }
        
        return await self.get_data("simple/price", params)
    
    async def get_defi_market_cap(self) -> Dict[str, Any]:
        """Get DeFi market cap data."""
        return await self.get_data("global/decentralized_finance_defi")


class DeFiProtocolManager:
    """Manager for DeFi protocols and data providers."""
    
    def __init__(self):
        self.protocols: Dict[str, ProtocolInfo] = {}
        self.tokens: Dict[str, TokenInfo] = {}
        self.providers: Dict[str, DeFiDataProvider] = {}
        
        # Initialize data providers
        self.providers['defillama'] = DeFiLlamaProvider()
        self.providers['coingecko'] = CoinGeckoProvider()
        
        # Protocol registry
        self._initialize_protocols()
        
    def _initialize_protocols(self):
        """Initialize known DeFi protocols."""
        protocols_data = [
            # AMM Protocols
            ("Uniswap V3", ProtocolType.AMM, ChainType.ETHEREUM, "0x1F98431c8aD98523631AE4a59f267346ea31F984"),
            ("PancakeSwap", ProtocolType.AMM, ChainType.BSC, "0x10ED43C718714eb63d5aA57B78B54704E256024E"),
            ("SushiSwap", ProtocolType.AMM, ChainType.ETHEREUM, "0xd9e1cE17f2641f24aE83637ab66a2cca9C378B9F"),
            ("QuickSwap", ProtocolType.AMM, ChainType.POLYGON, "0xa5E0829CaCEd8fFDD4De3c43696c57F7D7A678ff"),
            
            # Lending Protocols
            ("Aave", ProtocolType.LENDING, ChainType.ETHEREUM, "0x7d2768dE32b0b80b7a3454c06BdAc94A69DDc7A9"),
            ("Compound", ProtocolType.LENDING, ChainType.ETHEREUM, "0x3d9819210A31b4961b30EF54bE2aeD79B9c9Cd3B"),
            ("Venus", ProtocolType.LENDING, ChainType.BSC, "0xfD36E2c2a6789Db23113685031d7F16329158384"),
            
            # Yield Farming
            ("Yearn Finance", ProtocolType.YIELD_FARMING, ChainType.ETHEREUM, "0x0bc529c00C6401aEF6D220BE8C6Ea1667F6Ad93e"),
            ("Convex Finance", ProtocolType.YIELD_FARMING, ChainType.ETHEREUM, "0x4e3FBD56CD56c3e72c1403e103b45Db9da5B9D2B"),
            ("Beefy Finance", ProtocolType.YIELD_FARMING, ChainType.BSC, "0xCa3F508B8e4Dd382eE878A314789373D80A5190A"),
        ]
        
        for name, protocol_type, chain, contract in protocols_data:
            self.protocols[name.lower().replace(" ", "_")] = ProtocolInfo(
                name=name,
                protocol_type=protocol_type,
                chain=chain,
                contract_address=contract
            )
    
    async def update_protocol_data(self, protocol_name: str = None):
        """Update protocol data from external sources."""
        try:
            async with self.providers['defillama'] as provider:
                # Get all protocols data
                protocols_data = await provider.get_protocols()
                
                if not protocols_data:
                    logger.warning("No protocols data received from DeFiLlama")
                    return
                
                # Update protocol information
                for protocol_data in protocols_data:
                    name = protocol_data.get('name', '').lower().replace(" ", "_")
                    
                    if protocol_name and name != protocol_name:
                        continue
                    
                    if name in self.protocols:
                        protocol = self.protocols[name]
                        protocol.tvl = protocol_data.get('tvl', 0.0)
                        protocol.metadata.update({
                            'category': protocol_data.get('category'),
                            'chains': protocol_data.get('chains', []),
                            'change_1d': protocol_data.get('change_1d'),
                            'change_7d': protocol_data.get('change_7d'),
                            'mcap': protocol_data.get('mcap')
                        })
                
                logger.info(f"Updated protocol data for {len(self.protocols)} protocols")
                
        except Exception as e:
            logger.error(f"Error updating protocol data: {e}")
    
    async def get_yield_opportunities(self, min_apy: float = 5.0, min_tvl: float = 1000000) -> List[Dict[str, Any]]:
        """Get yield farming opportunities."""
        try:
            async with self.providers['defillama'] as provider:
                yields_data = await provider.get_yields()
                
                if not yields_data:
                    return []
                
                opportunities = []
                for pool in yields_data.get('data', []):
                    apy = pool.get('apy', 0)
                    tvl = pool.get('tvlUsd', 0)
                    
                    if apy >= min_apy and tvl >= min_tvl:
                        opportunities.append({
                            'pool_id': pool.get('pool'),
                            'project': pool.get('project'),
                            'symbol': pool.get('symbol'),
                            'chain': pool.get('chain'),
                            'apy': apy,
                            'apy_base': pool.get('apyBase', 0),
                            'apy_reward': pool.get('apyReward', 0),
                            'tvl_usd': tvl,
                            'il_risk': pool.get('ilRisk', 'unknown'),
                            'exposure': pool.get('exposure', 'single'),
                            'pool_meta': pool.get('poolMeta'),
                            'stablecoin': pool.get('stablecoin', False)
                        })
                
                # Sort by APY descending
                opportunities.sort(key=lambda x: x['apy'], reverse=True)
                
                logger.info(f"Found {len(opportunities)} yield opportunities")
                return opportunities
                
        except Exception as e:
            logger.error(f"Error getting yield opportunities: {e}")
            return []
    
    async def get_token_prices(self, token_symbols: List[str]) -> Dict[str, float]:
        """Get current token prices."""
        try:
            async with self.providers['coingecko'] as provider:
                # Convert symbols to CoinGecko IDs (simplified mapping)
                symbol_to_id = {
                    'BTC': 'bitcoin',
                    'ETH': 'ethereum',
                    'BNB': 'binancecoin',
                    'USDC': 'usd-coin',
                    'USDT': 'tether',
                    'DAI': 'dai',
                    'WETH': 'weth',
                    'WBTC': 'wrapped-bitcoin',
                    'UNI': 'uniswap',
                    'SUSHI': 'sushi',
                    'AAVE': 'aave',
                    'COMP': 'compound-governance-token'
                }
                
                token_ids = [symbol_to_id.get(symbol.upper(), symbol.lower()) for symbol in token_symbols]
                prices_data = await provider.get_token_price(token_ids)
                
                prices = {}
                for symbol in token_symbols:
                    token_id = symbol_to_id.get(symbol.upper(), symbol.lower())
                    if token_id in prices_data:
                        prices[symbol] = prices_data[token_id].get('usd', 0.0)
                
                return prices
                
        except Exception as e:
            logger.error(f"Error getting token prices: {e}")
            return {}
    
    def get_protocol_by_type(self, protocol_type: ProtocolType) -> List[ProtocolInfo]:
        """Get protocols by type."""
        return [protocol for protocol in self.protocols.values() 
                if protocol.protocol_type == protocol_type and protocol.is_active]
    
    def get_protocol_by_chain(self, chain: ChainType) -> List[ProtocolInfo]:
        """Get protocols by blockchain."""
        return [protocol for protocol in self.protocols.values() 
                if protocol.chain == chain and protocol.is_active]
    
    def calculate_protocol_metrics(self) -> Dict[str, Any]:
        """Calculate aggregate protocol metrics."""
        if not self.protocols:
            return {}
        
        active_protocols = [p for p in self.protocols.values() if p.is_active]
        
        total_tvl = sum(p.tvl for p in active_protocols)
        avg_apy = np.mean([p.apy for p in active_protocols if p.apy > 0])
        
        # Group by type
        by_type = defaultdict(list)
        for protocol in active_protocols:
            by_type[protocol.protocol_type.value].append(protocol)
        
        # Group by chain
        by_chain = defaultdict(list)
        for protocol in active_protocols:
            by_chain[protocol.chain.value].append(protocol)
        
        return {
            'total_protocols': len(active_protocols),
            'total_tvl': total_tvl,
            'average_apy': avg_apy,
            'protocols_by_type': {
                ptype: {
                    'count': len(protocols),
                    'total_tvl': sum(p.tvl for p in protocols),
                    'avg_apy': np.mean([p.apy for p in protocols if p.apy > 0]) if protocols else 0
                }
                for ptype, protocols in by_type.items()
            },
            'protocols_by_chain': {
                chain: {
                    'count': len(protocols),
                    'total_tvl': sum(p.tvl for p in protocols)
                }
                for chain, protocols in by_chain.items()
            }
        }
    
    async def get_defi_market_overview(self) -> Dict[str, Any]:
        """Get overall DeFi market overview."""
        try:
            async with self.providers['coingecko'] as provider:
                defi_data = await provider.get_defi_market_cap()
                
                overview = {
                    'total_market_cap': defi_data.get('defi_market_cap', 0),
                    'defi_dominance': defi_data.get('defi_dominance', 0),
                    'trading_volume_24h': defi_data.get('trading_volume_24h', 0),
                    'defi_to_eth_ratio': defi_data.get('defi_to_eth_ratio', 0),
                    'top_coins_count': len(defi_data.get('top_coins', [])),
                    'timestamp': time.time()
                }
                
                # Add protocol metrics
                protocol_metrics = self.calculate_protocol_metrics()
                overview.update(protocol_metrics)
                
                return overview
                
        except Exception as e:
            logger.error(f"Error getting DeFi market overview: {e}")
            return {}
    
    def get_protocol_info(self, protocol_name: str) -> Optional[ProtocolInfo]:
        """Get specific protocol information."""
        return self.protocols.get(protocol_name.lower().replace(" ", "_"))
    
    def add_custom_protocol(self, protocol_info: ProtocolInfo):
        """Add custom protocol to registry."""
        key = protocol_info.name.lower().replace(" ", "_")
        self.protocols[key] = protocol_info
        logger.info(f"Added custom protocol: {protocol_info.name}")
    
    def get_supported_chains(self) -> List[ChainType]:
        """Get list of supported blockchain networks."""
        chains = set()
        for protocol in self.protocols.values():
            chains.add(protocol.chain)
        return list(chains)
    
    def get_protocol_statistics(self) -> Dict[str, Any]:
        """Get comprehensive protocol statistics."""
        return {
            'protocol_count': len(self.protocols),
            'active_protocols': len([p for p in self.protocols.values() if p.is_active]),
            'supported_chains': len(self.get_supported_chains()),
            'protocol_types': len(set(p.protocol_type for p in self.protocols.values())),
            'total_tvl': sum(p.tvl for p in self.protocols.values()),
            'protocols_by_type': {
                ptype.value: len([p for p in self.protocols.values() if p.protocol_type == ptype])
                for ptype in ProtocolType
            },
            'protocols_by_chain': {
                chain.value: len([p for p in self.protocols.values() if p.chain == chain])
                for chain in ChainType
            }
        }


# Global instance
defi_protocol_manager = DeFiProtocolManager()
