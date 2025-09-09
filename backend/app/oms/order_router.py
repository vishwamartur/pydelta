"""
Smart Order Router - Advanced order routing across multiple venues.
Implements sophisticated routing algorithms for optimal execution.
"""

import asyncio
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)

class VenueType(Enum):
    CENTRALIZED_EXCHANGE = "centralized_exchange"
    DECENTRALIZED_EXCHANGE = "decentralized_exchange"
    DARK_POOL = "dark_pool"
    MARKET_MAKER = "market_maker"

class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    ICEBERG = "iceberg"
    TWAP = "twap"
    VWAP = "vwap"
    IMPLEMENTATION_SHORTFALL = "implementation_shortfall"

class OrderSide(Enum):
    BUY = "buy"
    SELL = "sell"

@dataclass
class Venue:
    """Trading venue configuration."""
    id: str
    name: str
    venue_type: VenueType
    supported_symbols: List[str]
    fee_rate: float
    min_order_size: float
    max_order_size: float
    latency_ms: float
    reliability_score: float  # 0-1
    liquidity_score: float   # 0-1
    is_active: bool = True
    api_endpoint: Optional[str] = None
    
@dataclass
class OrderRequest:
    """Order request from client."""
    symbol: str
    side: OrderSide
    quantity: float
    order_type: OrderType
    price: Optional[float] = None
    time_in_force: str = "GTC"
    client_order_id: Optional[str] = None
    max_participation_rate: float = 0.1  # Max % of volume
    urgency: float = 0.5  # 0=patient, 1=urgent
    allow_partial_fills: bool = True
    min_fill_size: Optional[float] = None
    max_slippage: float = 0.01  # 1%
    preferred_venues: List[str] = field(default_factory=list)
    excluded_venues: List[str] = field(default_factory=list)

@dataclass
class RouteSegment:
    """Individual routing segment."""
    venue_id: str
    quantity: float
    price: Optional[float]
    expected_fill_time: float
    expected_cost: float
    confidence: float
    priority: int

@dataclass
class RoutingPlan:
    """Complete routing plan for an order."""
    order_id: str
    segments: List[RouteSegment]
    total_expected_cost: float
    total_expected_time: float
    risk_score: float
    confidence: float
    created_at: float

class SmartOrderRouter:
    """
    Advanced smart order router with multi-venue optimization.
    """
    
    def __init__(self):
        self.venues: Dict[str, Venue] = {}
        self.market_data: Dict[str, Dict] = {}
        self.historical_performance: Dict[str, List] = {}
        self.routing_cache: Dict[str, RoutingPlan] = {}
        self.cache_ttl = 30  # seconds
        
        # Routing weights
        self.cost_weight = 0.4
        self.speed_weight = 0.3
        self.reliability_weight = 0.2
        self.liquidity_weight = 0.1
        
        self._initialize_venues()
        
    def _initialize_venues(self):
        """Initialize default venues."""
        venues = [
            Venue(
                id="delta_exchange",
                name="Delta Exchange",
                venue_type=VenueType.CENTRALIZED_EXCHANGE,
                supported_symbols=["BTCUSDT", "ETHUSDT", "ADAUSDT"],
                fee_rate=0.0005,
                min_order_size=1.0,
                max_order_size=1000000.0,
                latency_ms=50.0,
                reliability_score=0.95,
                liquidity_score=0.8
            ),
            Venue(
                id="uniswap_v3",
                name="Uniswap V3",
                venue_type=VenueType.DECENTRALIZED_EXCHANGE,
                supported_symbols=["ETHUSDT", "WBTCETH", "USDCETH"],
                fee_rate=0.003,
                min_order_size=0.01,
                max_order_size=100000.0,
                latency_ms=15000.0,  # Block time
                reliability_score=0.99,
                liquidity_score=0.9
            ),
            Venue(
                id="dark_pool_alpha",
                name="Dark Pool Alpha",
                venue_type=VenueType.DARK_POOL,
                supported_symbols=["BTCUSDT", "ETHUSDT"],
                fee_rate=0.0002,
                min_order_size=100.0,
                max_order_size=500000.0,
                latency_ms=200.0,
                reliability_score=0.85,
                liquidity_score=0.6
            )
        ]
        
        for venue in venues:
            self.venues[venue.id] = venue
            
    async def route_order(self, order_request: OrderRequest) -> RoutingPlan:
        """
        Route order across optimal venues.
        """
        try:
            # Check cache first
            cache_key = self._generate_cache_key(order_request)
            if cache_key in self.routing_cache:
                cached_plan = self.routing_cache[cache_key]
                if time.time() - cached_plan.created_at < self.cache_ttl:
                    return cached_plan
            
            # Get available venues for symbol
            available_venues = self._get_available_venues(order_request.symbol)
            
            # Filter venues based on preferences
            filtered_venues = self._filter_venues(available_venues, order_request)
            
            if not filtered_venues:
                raise ValueError(f"No available venues for {order_request.symbol}")
            
            # Get market data for routing decision
            market_data = await self._get_market_data(order_request.symbol, filtered_venues)
            
            # Calculate optimal routing
            routing_plan = await self._calculate_optimal_routing(
                order_request, filtered_venues, market_data
            )
            
            # Cache the plan
            self.routing_cache[cache_key] = routing_plan
            
            logger.info(f"Generated routing plan for {order_request.symbol}: "
                       f"{len(routing_plan.segments)} segments, "
                       f"expected cost: {routing_plan.total_expected_cost:.4f}")
            
            return routing_plan
            
        except Exception as e:
            logger.error(f"Error routing order: {e}")
            raise
    
    def _get_available_venues(self, symbol: str) -> List[Venue]:
        """Get venues that support the symbol."""
        return [
            venue for venue in self.venues.values()
            if venue.is_active and symbol in venue.supported_symbols
        ]
    
    def _filter_venues(self, venues: List[Venue], order_request: OrderRequest) -> List[Venue]:
        """Filter venues based on order preferences."""
        filtered = venues.copy()
        
        # Apply preferred venues
        if order_request.preferred_venues:
            filtered = [v for v in filtered if v.id in order_request.preferred_venues]
        
        # Remove excluded venues
        if order_request.excluded_venues:
            filtered = [v for v in filtered if v.id not in order_request.excluded_venues]
        
        # Filter by order size constraints
        filtered = [
            v for v in filtered
            if v.min_order_size <= order_request.quantity <= v.max_order_size
        ]
        
        return filtered
    
    async def _get_market_data(self, symbol: str, venues: List[Venue]) -> Dict[str, Dict]:
        """Get current market data for venues."""
        market_data = {}
        
        for venue in venues:
            # Simulate market data - in production, fetch from actual venues
            market_data[venue.id] = {
                "bid": 50000.0 + np.random.normal(0, 100),
                "ask": 50050.0 + np.random.normal(0, 100),
                "bid_size": np.random.uniform(1, 100),
                "ask_size": np.random.uniform(1, 100),
                "last_price": 50025.0 + np.random.normal(0, 50),
                "volume_24h": np.random.uniform(1000, 10000),
                "spread": 50.0 + np.random.uniform(-10, 10)
            }
        
        return market_data
    
    async def _calculate_optimal_routing(
        self, 
        order_request: OrderRequest, 
        venues: List[Venue], 
        market_data: Dict[str, Dict]
    ) -> RoutingPlan:
        """Calculate optimal routing plan."""
        
        # Score each venue
        venue_scores = {}
        for venue in venues:
            score = self._calculate_venue_score(venue, market_data[venue.id], order_request)
            venue_scores[venue.id] = score
        
        # Sort venues by score
        sorted_venues = sorted(venues, key=lambda v: venue_scores[v.id], reverse=True)
        
        # Allocate quantity across venues
        segments = []
        remaining_quantity = order_request.quantity
        
        for i, venue in enumerate(sorted_venues):
            if remaining_quantity <= 0:
                break
                
            # Calculate allocation for this venue
            allocation = self._calculate_venue_allocation(
                venue, remaining_quantity, order_request, market_data[venue.id]
            )
            
            if allocation > 0:
                segment = RouteSegment(
                    venue_id=venue.id,
                    quantity=allocation,
                    price=self._estimate_execution_price(venue, order_request, market_data[venue.id]),
                    expected_fill_time=self._estimate_fill_time(venue, allocation),
                    expected_cost=self._estimate_execution_cost(venue, allocation, market_data[venue.id]),
                    confidence=venue_scores[venue.id],
                    priority=i
                )
                segments.append(segment)
                remaining_quantity -= allocation
        
        # Calculate plan metrics
        total_cost = sum(s.expected_cost for s in segments)
        total_time = max(s.expected_fill_time for s in segments) if segments else 0
        risk_score = self._calculate_plan_risk(segments, venues)
        confidence = np.mean([s.confidence for s in segments]) if segments else 0
        
        return RoutingPlan(
            order_id=order_request.client_order_id or f"route_{int(time.time())}",
            segments=segments,
            total_expected_cost=total_cost,
            total_expected_time=total_time,
            risk_score=risk_score,
            confidence=confidence,
            created_at=time.time()
        )
    
    def _calculate_venue_score(self, venue: Venue, market_data: Dict, order_request: OrderRequest) -> float:
        """Calculate venue score for routing decision."""
        
        # Cost score (lower is better)
        spread = market_data["spread"]
        cost_score = 1.0 / (1.0 + spread * venue.fee_rate)
        
        # Speed score (lower latency is better)
        speed_score = 1.0 / (1.0 + venue.latency_ms / 1000.0)
        
        # Reliability score
        reliability_score = venue.reliability_score
        
        # Liquidity score
        liquidity_score = venue.liquidity_score
        
        # Weighted combination
        total_score = (
            self.cost_weight * cost_score +
            self.speed_weight * speed_score +
            self.reliability_weight * reliability_score +
            self.liquidity_weight * liquidity_score
        )
        
        return total_score
    
    def _calculate_venue_allocation(
        self, 
        venue: Venue, 
        remaining_quantity: float, 
        order_request: OrderRequest,
        market_data: Dict
    ) -> float:
        """Calculate how much quantity to allocate to this venue."""
        
        # Consider venue capacity
        available_liquidity = market_data["bid_size"] if order_request.side == OrderSide.SELL else market_data["ask_size"]
        
        # Respect participation rate limits
        max_participation = market_data["volume_24h"] * order_request.max_participation_rate
        
        # Calculate allocation
        max_allocation = min(
            remaining_quantity,
            venue.max_order_size,
            available_liquidity * 0.5,  # Don't consume all liquidity
            max_participation
        )
        
        # Allocation strategy based on urgency
        if order_request.urgency > 0.8:
            # Urgent: allocate more to top venues
            allocation_ratio = 0.6
        elif order_request.urgency < 0.3:
            # Patient: spread more evenly
            allocation_ratio = 0.2
        else:
            # Balanced
            allocation_ratio = 0.4
            
        allocation = min(max_allocation, remaining_quantity * allocation_ratio)
        
        return max(0, allocation)
    
    def _estimate_execution_price(self, venue: Venue, order_request: OrderRequest, market_data: Dict) -> float:
        """Estimate execution price at venue."""
        if order_request.side == OrderSide.BUY:
            return market_data["ask"]
        else:
            return market_data["bid"]
    
    def _estimate_fill_time(self, venue: Venue, quantity: float) -> float:
        """Estimate time to fill order at venue."""
        base_time = venue.latency_ms / 1000.0
        
        # Add time based on quantity (larger orders take longer)
        quantity_factor = 1.0 + (quantity / venue.max_order_size) * 2.0
        
        return base_time * quantity_factor
    
    def _estimate_execution_cost(self, venue: Venue, quantity: float, market_data: Dict) -> float:
        """Estimate total execution cost."""
        price = market_data["last_price"]
        notional = quantity * price
        
        # Trading fees
        fee_cost = notional * venue.fee_rate
        
        # Market impact (simplified)
        impact_cost = notional * 0.0001 * (quantity / 1000.0)
        
        return fee_cost + impact_cost
    
    def _calculate_plan_risk(self, segments: List[RouteSegment], venues: List[Venue]) -> float:
        """Calculate overall risk score for routing plan."""
        if not segments:
            return 1.0
        
        # Venue concentration risk
        venue_count = len(set(s.venue_id for s in segments))
        concentration_risk = 1.0 / venue_count
        
        # Execution risk based on venue reliability
        venue_dict = {v.id: v for v in venues}
        reliability_risk = 1.0 - np.mean([
            venue_dict[s.venue_id].reliability_score for s in segments
        ])
        
        # Time risk (longer execution = higher risk)
        max_time = max(s.expected_fill_time for s in segments)
        time_risk = min(1.0, max_time / 3600.0)  # Normalize to 1 hour
        
        return (concentration_risk + reliability_risk + time_risk) / 3.0
    
    def _generate_cache_key(self, order_request: OrderRequest) -> str:
        """Generate cache key for routing plan."""
        return f"{order_request.symbol}_{order_request.side.value}_{order_request.quantity}_{order_request.urgency}"
    
    def add_venue(self, venue: Venue):
        """Add new trading venue."""
        self.venues[venue.id] = venue
        logger.info(f"Added venue: {venue.name}")
    
    def update_venue_status(self, venue_id: str, is_active: bool):
        """Update venue active status."""
        if venue_id in self.venues:
            self.venues[venue_id].is_active = is_active
            logger.info(f"Updated venue {venue_id} status: {is_active}")
    
    def get_routing_statistics(self) -> Dict[str, Any]:
        """Get routing performance statistics."""
        return {
            "total_venues": len(self.venues),
            "active_venues": len([v for v in self.venues.values() if v.is_active]),
            "cached_plans": len(self.routing_cache),
            "venue_types": {
                vt.value: len([v for v in self.venues.values() if v.venue_type == vt])
                for vt in VenueType
            }
        }

# Global router instance
smart_order_router = SmartOrderRouter()
