"""
Execution Algorithms Engine - Advanced algorithmic execution strategies.
Implements TWAP, VWAP, Implementation Shortfall, and custom algorithms.
"""

import asyncio
import time
import math
from typing import Dict, List, Optional, Tuple, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import numpy as np
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)

class AlgorithmType(Enum):
    TWAP = "twap"  # Time Weighted Average Price
    VWAP = "vwap"  # Volume Weighted Average Price
    IMPLEMENTATION_SHORTFALL = "implementation_shortfall"
    ARRIVAL_PRICE = "arrival_price"
    PARTICIPATION_RATE = "participation_rate"
    ICEBERG = "iceberg"
    SNIPER = "sniper"

class ExecutionStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"

@dataclass
class AlgorithmParameters:
    """Base parameters for execution algorithms."""
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    max_participation_rate: float = 0.1
    min_fill_size: float = 1.0
    max_slice_size: Optional[float] = None
    urgency: float = 0.5  # 0=patient, 1=aggressive
    allow_cross_market: bool = True
    price_limit: Optional[float] = None

@dataclass
class TWAPParameters(AlgorithmParameters):
    """TWAP-specific parameters."""
    time_slices: int = 10
    randomize_timing: bool = True
    timing_variance: float = 0.2  # ±20% variance

@dataclass
class VWAPParameters(AlgorithmParameters):
    """VWAP-specific parameters."""
    volume_profile_lookback: int = 20  # days
    volume_curve_smoothing: float = 0.1
    adaptive_participation: bool = True

@dataclass
class ImplementationShortfallParameters(AlgorithmParameters):
    """Implementation Shortfall parameters."""
    risk_aversion: float = 0.5  # 0=cost-focused, 1=risk-focused
    market_impact_model: str = "linear"
    temporary_impact_decay: float = 0.5
    permanent_impact_factor: float = 0.1

@dataclass
class ExecutionSlice:
    """Individual execution slice."""
    slice_id: str
    quantity: float
    target_time: float
    price_limit: Optional[float]
    venue_id: Optional[str]
    status: ExecutionStatus = ExecutionStatus.PENDING
    filled_quantity: float = 0.0
    average_price: float = 0.0
    created_at: float = field(default_factory=time.time)

@dataclass
class ExecutionPlan:
    """Complete execution plan."""
    plan_id: str
    algorithm_type: AlgorithmType
    total_quantity: float
    slices: List[ExecutionSlice]
    parameters: AlgorithmParameters
    status: ExecutionStatus = ExecutionStatus.PENDING
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None

class ExecutionAlgorithm(ABC):
    """Base class for execution algorithms."""
    
    def __init__(self, algorithm_type: AlgorithmType):
        self.algorithm_type = algorithm_type
        self.market_data_callback: Optional[Callable] = None
        self.execution_callback: Optional[Callable] = None
        
    @abstractmethod
    async def generate_execution_plan(
        self, 
        symbol: str,
        side: str,
        quantity: float,
        parameters: AlgorithmParameters
    ) -> ExecutionPlan:
        """Generate execution plan for the algorithm."""
        pass
    
    @abstractmethod
    async def execute_slice(self, slice_obj: ExecutionSlice, market_data: Dict) -> Dict:
        """Execute individual slice."""
        pass

class TWAPAlgorithm(ExecutionAlgorithm):
    """Time Weighted Average Price algorithm."""
    
    def __init__(self):
        super().__init__(AlgorithmType.TWAP)
    
    async def generate_execution_plan(
        self, 
        symbol: str,
        side: str,
        quantity: float,
        parameters: TWAPParameters
    ) -> ExecutionPlan:
        """Generate TWAP execution plan."""
        
        # Calculate time parameters
        start_time = parameters.start_time or time.time()
        duration = (parameters.end_time or (start_time + 3600)) - start_time
        slice_duration = duration / parameters.time_slices
        
        # Calculate slice quantities
        base_slice_size = quantity / parameters.time_slices
        slices = []
        
        for i in range(parameters.time_slices):
            # Add randomization if enabled
            if parameters.randomize_timing:
                time_variance = np.random.uniform(
                    -parameters.timing_variance, 
                    parameters.timing_variance
                )
                slice_time = start_time + (i * slice_duration) * (1 + time_variance)
            else:
                slice_time = start_time + (i * slice_duration)
            
            # Calculate slice quantity
            if i == parameters.time_slices - 1:
                # Last slice gets remaining quantity
                slice_quantity = quantity - sum(s.quantity for s in slices)
            else:
                slice_quantity = base_slice_size
            
            slice_obj = ExecutionSlice(
                slice_id=f"twap_{i}_{int(time.time())}",
                quantity=slice_quantity,
                target_time=slice_time,
                price_limit=parameters.price_limit,
                venue_id=None
            )
            slices.append(slice_obj)
        
        return ExecutionPlan(
            plan_id=f"twap_plan_{int(time.time())}",
            algorithm_type=AlgorithmType.TWAP,
            total_quantity=quantity,
            slices=slices,
            parameters=parameters
        )
    
    async def execute_slice(self, slice_obj: ExecutionSlice, market_data: Dict) -> Dict:
        """Execute TWAP slice."""
        # Simulate execution
        current_price = market_data.get("last_price", 50000.0)
        
        # Add some market impact
        impact = slice_obj.quantity / 1000.0 * 0.001  # 0.1% per 1000 units
        execution_price = current_price * (1 + impact)
        
        # Simulate partial fill
        fill_ratio = np.random.uniform(0.8, 1.0)
        filled_quantity = slice_obj.quantity * fill_ratio
        
        return {
            "filled_quantity": filled_quantity,
            "average_price": execution_price,
            "status": ExecutionStatus.COMPLETED if fill_ratio > 0.95 else ExecutionStatus.RUNNING
        }

class VWAPAlgorithm(ExecutionAlgorithm):
    """Volume Weighted Average Price algorithm."""
    
    def __init__(self):
        super().__init__(AlgorithmType.VWAP)
        self.volume_profile = {}
    
    async def generate_execution_plan(
        self, 
        symbol: str,
        side: str,
        quantity: float,
        parameters: VWAPParameters
    ) -> ExecutionPlan:
        """Generate VWAP execution plan."""
        
        # Get historical volume profile
        volume_profile = await self._get_volume_profile(symbol, parameters.volume_profile_lookback)
        
        # Calculate execution schedule based on volume profile
        start_time = parameters.start_time or time.time()
        duration = (parameters.end_time or (start_time + 3600)) - start_time
        
        slices = []
        total_volume_weight = sum(volume_profile.values())
        
        for i, (time_bucket, volume_weight) in enumerate(volume_profile.items()):
            # Calculate slice timing
            slice_time = start_time + (i * duration / len(volume_profile))
            
            # Calculate slice quantity based on volume profile
            volume_ratio = volume_weight / total_volume_weight
            slice_quantity = quantity * volume_ratio
            
            # Adjust for participation rate
            max_slice_size = volume_weight * parameters.max_participation_rate
            slice_quantity = min(slice_quantity, max_slice_size)
            
            if slice_quantity > parameters.min_fill_size:
                slice_obj = ExecutionSlice(
                    slice_id=f"vwap_{i}_{int(time.time())}",
                    quantity=slice_quantity,
                    target_time=slice_time,
                    price_limit=parameters.price_limit,
                    venue_id=None
                )
                slices.append(slice_obj)
        
        return ExecutionPlan(
            plan_id=f"vwap_plan_{int(time.time())}",
            algorithm_type=AlgorithmType.VWAP,
            total_quantity=quantity,
            slices=slices,
            parameters=parameters
        )
    
    async def _get_volume_profile(self, symbol: str, lookback_days: int) -> Dict[int, float]:
        """Get historical volume profile."""
        # Simulate volume profile - in production, fetch from market data
        profile = {}
        for hour in range(24):
            # Simulate typical trading volume pattern
            if 8 <= hour <= 16:  # Trading hours
                volume = 1000 + np.random.normal(500, 100)
            else:
                volume = 200 + np.random.normal(50, 20)
            profile[hour] = max(volume, 10)
        
        return profile
    
    async def execute_slice(self, slice_obj: ExecutionSlice, market_data: Dict) -> Dict:
        """Execute VWAP slice."""
        current_price = market_data.get("last_price", 50000.0)
        
        # VWAP execution tries to match market volume
        market_volume = market_data.get("volume_1m", 100)
        participation_rate = min(slice_obj.quantity / market_volume, 0.2)
        
        # Adjust execution price based on participation
        price_impact = participation_rate * 0.001
        execution_price = current_price * (1 + price_impact)
        
        # Simulate execution
        fill_ratio = np.random.uniform(0.9, 1.0)
        filled_quantity = slice_obj.quantity * fill_ratio
        
        return {
            "filled_quantity": filled_quantity,
            "average_price": execution_price,
            "status": ExecutionStatus.COMPLETED if fill_ratio > 0.98 else ExecutionStatus.RUNNING
        }

class ImplementationShortfallAlgorithm(ExecutionAlgorithm):
    """Implementation Shortfall algorithm - minimizes total cost including market impact."""
    
    def __init__(self):
        super().__init__(AlgorithmType.IMPLEMENTATION_SHORTFALL)
    
    async def generate_execution_plan(
        self, 
        symbol: str,
        side: str,
        quantity: float,
        parameters: ImplementationShortfallParameters
    ) -> ExecutionPlan:
        """Generate Implementation Shortfall execution plan."""
        
        # Calculate optimal execution trajectory
        start_time = parameters.start_time or time.time()
        duration = (parameters.end_time or (start_time + 3600)) - start_time
        
        # Use Almgren-Chriss model for optimal trajectory
        trajectory = self._calculate_optimal_trajectory(
            quantity, duration, parameters
        )
        
        slices = []
        for i, (time_offset, slice_quantity) in enumerate(trajectory):
            slice_time = start_time + time_offset
            
            slice_obj = ExecutionSlice(
                slice_id=f"is_{i}_{int(time.time())}",
                quantity=slice_quantity,
                target_time=slice_time,
                price_limit=parameters.price_limit,
                venue_id=None
            )
            slices.append(slice_obj)
        
        return ExecutionPlan(
            plan_id=f"is_plan_{int(time.time())}",
            algorithm_type=AlgorithmType.IMPLEMENTATION_SHORTFALL,
            total_quantity=quantity,
            slices=slices,
            parameters=parameters
        )
    
    def _calculate_optimal_trajectory(
        self, 
        quantity: float, 
        duration: float, 
        parameters: ImplementationShortfallParameters
    ) -> List[Tuple[float, float]]:
        """Calculate optimal execution trajectory using Almgren-Chriss model."""
        
        # Model parameters
        sigma = 0.02  # Volatility
        gamma = parameters.risk_aversion
        eta = 0.001   # Temporary impact parameter
        
        # Calculate optimal trajectory
        num_slices = max(10, int(duration / 300))  # Every 5 minutes
        dt = duration / num_slices
        
        trajectory = []
        remaining_quantity = quantity
        
        for i in range(num_slices):
            t = i * dt
            
            # Optimal execution rate (simplified)
            if i == num_slices - 1:
                # Execute remaining quantity
                slice_quantity = remaining_quantity
            else:
                # Calculate optimal slice size
                time_factor = math.exp(-gamma * (duration - t))
                slice_quantity = remaining_quantity * (1 - time_factor) / num_slices
                slice_quantity = min(slice_quantity, remaining_quantity * 0.2)  # Max 20% per slice
            
            if slice_quantity > 0:
                trajectory.append((t, slice_quantity))
                remaining_quantity -= slice_quantity
        
        return trajectory
    
    async def execute_slice(self, slice_obj: ExecutionSlice, market_data: Dict) -> Dict:
        """Execute Implementation Shortfall slice."""
        current_price = market_data.get("last_price", 50000.0)
        
        # Calculate market impact based on slice size
        market_volume = market_data.get("volume_1m", 100)
        participation_rate = slice_obj.quantity / market_volume
        
        # Temporary impact (recovers over time)
        temporary_impact = participation_rate * 0.001
        
        # Permanent impact (doesn't recover)
        permanent_impact = participation_rate * 0.0005
        
        total_impact = temporary_impact + permanent_impact
        execution_price = current_price * (1 + total_impact)
        
        # High fill ratio for IS algorithm
        fill_ratio = np.random.uniform(0.95, 1.0)
        filled_quantity = slice_obj.quantity * fill_ratio
        
        return {
            "filled_quantity": filled_quantity,
            "average_price": execution_price,
            "status": ExecutionStatus.COMPLETED if fill_ratio > 0.98 else ExecutionStatus.RUNNING,
            "market_impact": total_impact
        }

class ExecutionAlgorithmEngine:
    """
    Main execution algorithm engine that manages all algorithms.
    """
    
    def __init__(self):
        self.algorithms: Dict[AlgorithmType, ExecutionAlgorithm] = {
            AlgorithmType.TWAP: TWAPAlgorithm(),
            AlgorithmType.VWAP: VWAPAlgorithm(),
            AlgorithmType.IMPLEMENTATION_SHORTFALL: ImplementationShortfallAlgorithm()
        }
        
        self.active_plans: Dict[str, ExecutionPlan] = {}
        self.execution_history: List[ExecutionPlan] = []
        
    async def create_execution_plan(
        self,
        algorithm_type: AlgorithmType,
        symbol: str,
        side: str,
        quantity: float,
        parameters: AlgorithmParameters
    ) -> ExecutionPlan:
        """Create new execution plan."""
        
        if algorithm_type not in self.algorithms:
            raise ValueError(f"Unsupported algorithm: {algorithm_type}")
        
        algorithm = self.algorithms[algorithm_type]
        plan = await algorithm.generate_execution_plan(symbol, side, quantity, parameters)
        
        self.active_plans[plan.plan_id] = plan
        
        logger.info(f"Created {algorithm_type.value} execution plan: "
                   f"{len(plan.slices)} slices for {quantity} {symbol}")
        
        return plan
    
    async def execute_plan(self, plan_id: str) -> Dict[str, Any]:
        """Execute an execution plan."""
        
        if plan_id not in self.active_plans:
            raise ValueError(f"Plan not found: {plan_id}")
        
        plan = self.active_plans[plan_id]
        plan.status = ExecutionStatus.RUNNING
        plan.started_at = time.time()
        
        algorithm = self.algorithms[plan.algorithm_type]
        
        # Execute slices
        total_filled = 0.0
        total_cost = 0.0
        
        for slice_obj in plan.slices:
            if slice_obj.target_time > time.time():
                # Wait for slice time
                await asyncio.sleep(slice_obj.target_time - time.time())
            
            # Get current market data
            market_data = await self._get_market_data(plan_id)
            
            # Execute slice
            result = await algorithm.execute_slice(slice_obj, market_data)
            
            # Update slice
            slice_obj.filled_quantity = result["filled_quantity"]
            slice_obj.average_price = result["average_price"]
            slice_obj.status = result["status"]
            
            total_filled += result["filled_quantity"]
            total_cost += result["filled_quantity"] * result["average_price"]
        
        # Complete plan
        plan.status = ExecutionStatus.COMPLETED
        plan.completed_at = time.time()
        
        # Move to history
        self.execution_history.append(plan)
        del self.active_plans[plan_id]
        
        return {
            "plan_id": plan_id,
            "status": "completed",
            "total_filled": total_filled,
            "average_price": total_cost / total_filled if total_filled > 0 else 0,
            "execution_time": plan.completed_at - plan.started_at
        }
    
    async def _get_market_data(self, plan_id: str) -> Dict:
        """Get current market data for execution."""
        # Simulate market data
        return {
            "last_price": 50000.0 + np.random.normal(0, 100),
            "bid": 49950.0 + np.random.normal(0, 50),
            "ask": 50050.0 + np.random.normal(0, 50),
            "volume_1m": np.random.uniform(50, 200),
            "timestamp": time.time()
        }
    
    def get_plan_status(self, plan_id: str) -> Dict[str, Any]:
        """Get execution plan status."""
        if plan_id in self.active_plans:
            plan = self.active_plans[plan_id]
        else:
            # Check history
            plan = next((p for p in self.execution_history if p.plan_id == plan_id), None)
            if not plan:
                raise ValueError(f"Plan not found: {plan_id}")
        
        total_filled = sum(s.filled_quantity for s in plan.slices)
        total_target = sum(s.quantity for s in plan.slices)
        
        return {
            "plan_id": plan_id,
            "algorithm_type": plan.algorithm_type.value,
            "status": plan.status.value,
            "progress": total_filled / total_target if total_target > 0 else 0,
            "slices_completed": len([s for s in plan.slices if s.status == ExecutionStatus.COMPLETED]),
            "total_slices": len(plan.slices),
            "created_at": plan.created_at,
            "started_at": plan.started_at,
            "completed_at": plan.completed_at
        }
    
    def get_algorithm_statistics(self) -> Dict[str, Any]:
        """Get algorithm performance statistics."""
        return {
            "available_algorithms": [alg.value for alg in self.algorithms.keys()],
            "active_plans": len(self.active_plans),
            "completed_plans": len(self.execution_history),
            "algorithm_usage": {
                alg.value: len([p for p in self.execution_history if p.algorithm_type == alg])
                for alg in AlgorithmType
            }
        }

# Global execution engine instance
execution_algorithm_engine = ExecutionAlgorithmEngine()
