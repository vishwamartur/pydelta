"""
Market Impact Model - Advanced market impact estimation and optimization.
Implements multiple market impact models for execution cost estimation.
"""

import time
import math
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
import numpy as np
from scipy import optimize
import logging

logger = logging.getLogger(__name__)

class ImpactModel(Enum):
    LINEAR = "linear"
    SQUARE_ROOT = "square_root"
    ALMGREN_CHRISS = "almgren_chriss"
    BARRA = "barra"
    ADAPTIVE = "adaptive"

class MarketRegime(Enum):
    NORMAL = "normal"
    VOLATILE = "volatile"
    TRENDING = "trending"
    ILLIQUID = "illiquid"

@dataclass
class MarketData:
    """Market data for impact calculation."""
    symbol: str
    price: float
    bid: float
    ask: float
    spread: float
    volume_1m: float
    volume_1h: float
    volume_24h: float
    volatility: float
    timestamp: float

@dataclass
class ImpactParameters:
    """Parameters for market impact models."""
    # Linear model parameters
    linear_coefficient: float = 0.001
    
    # Square root model parameters
    sqrt_coefficient: float = 0.01
    sqrt_exponent: float = 0.5
    
    # Almgren-Chriss parameters
    permanent_impact: float = 0.0001
    temporary_impact: float = 0.001
    volatility: float = 0.02
    
    # Barra parameters
    barra_alpha: float = 0.0001
    barra_beta: float = 0.6
    
    # Market microstructure
    tick_size: float = 0.01
    lot_size: float = 1.0
    
    # Regime adjustments
    regime_multipliers: Dict[MarketRegime, float] = None
    
    def __post_init__(self):
        if self.regime_multipliers is None:
            self.regime_multipliers = {
                MarketRegime.NORMAL: 1.0,
                MarketRegime.VOLATILE: 1.5,
                MarketRegime.TRENDING: 0.8,
                MarketRegime.ILLIQUID: 2.0
            }

@dataclass
class ImpactEstimate:
    """Market impact estimation result."""
    temporary_impact: float
    permanent_impact: float
    total_impact: float
    impact_bps: float  # Basis points
    confidence: float
    model_used: ImpactModel
    market_regime: MarketRegime
    estimated_at: float

class MarketImpactModel:
    """
    Advanced market impact model with multiple estimation approaches.
    """
    
    def __init__(self):
        self.parameters: Dict[str, ImpactParameters] = {}
        self.historical_impacts: Dict[str, List[ImpactEstimate]] = {}
        self.model_weights: Dict[ImpactModel, float] = {
            ImpactModel.LINEAR: 0.2,
            ImpactModel.SQUARE_ROOT: 0.3,
            ImpactModel.ALMGREN_CHRISS: 0.3,
            ImpactModel.BARRA: 0.2
        }
        
        # Initialize default parameters
        self._initialize_default_parameters()
        
    def _initialize_default_parameters(self):
        """Initialize default parameters for common symbols."""
        symbols = ["BTCUSDT", "ETHUSDT", "ADAUSDT"]
        
        for symbol in symbols:
            self.parameters[symbol] = ImpactParameters()
            self.historical_impacts[symbol] = []
    
    async def estimate_impact(
        self,
        symbol: str,
        quantity: float,
        side: str,  # "buy" or "sell"
        market_data: MarketData,
        model: ImpactModel = ImpactModel.ADAPTIVE
    ) -> ImpactEstimate:
        """
        Estimate market impact for a trade.
        """
        try:
            # Get parameters for symbol
            params = self.parameters.get(symbol, ImpactParameters())
            
            # Detect market regime
            regime = self._detect_market_regime(market_data)
            
            # Calculate impact based on model
            if model == ImpactModel.ADAPTIVE:
                impact = await self._adaptive_impact_estimate(
                    symbol, quantity, side, market_data, params, regime
                )
            else:
                impact = await self._single_model_estimate(
                    model, quantity, side, market_data, params, regime
                )
            
            # Store historical impact
            self.historical_impacts[symbol].append(impact)
            
            # Keep only recent history
            if len(self.historical_impacts[symbol]) > 1000:
                self.historical_impacts[symbol] = self.historical_impacts[symbol][-1000:]
            
            logger.info(f"Estimated impact for {quantity} {symbol}: "
                       f"{impact.impact_bps:.2f} bps ({impact.model_used.value})")
            
            return impact
            
        except Exception as e:
            logger.error(f"Error estimating market impact: {e}")
            raise
    
    async def _adaptive_impact_estimate(
        self,
        symbol: str,
        quantity: float,
        side: str,
        market_data: MarketData,
        params: ImpactParameters,
        regime: MarketRegime
    ) -> ImpactEstimate:
        """
        Adaptive impact estimation using ensemble of models.
        """
        
        # Calculate impact using all models
        model_estimates = {}
        
        for model_type in [ImpactModel.LINEAR, ImpactModel.SQUARE_ROOT, 
                          ImpactModel.ALMGREN_CHRISS, ImpactModel.BARRA]:
            try:
                estimate = await self._single_model_estimate(
                    model_type, quantity, side, market_data, params, regime
                )
                model_estimates[model_type] = estimate
            except Exception as e:
                logger.warning(f"Failed to calculate {model_type.value} impact: {e}")
        
        if not model_estimates:
            raise ValueError("No impact models succeeded")
        
        # Weighted ensemble
        total_weight = 0.0
        weighted_temporary = 0.0
        weighted_permanent = 0.0
        weighted_confidence = 0.0
        
        for model_type, estimate in model_estimates.items():
            weight = self.model_weights.get(model_type, 0.25)
            total_weight += weight
            weighted_temporary += estimate.temporary_impact * weight
            weighted_permanent += estimate.permanent_impact * weight
            weighted_confidence += estimate.confidence * weight
        
        # Normalize
        if total_weight > 0:
            weighted_temporary /= total_weight
            weighted_permanent /= total_weight
            weighted_confidence /= total_weight
        
        total_impact = weighted_temporary + weighted_permanent
        impact_bps = (total_impact / market_data.price) * 10000
        
        return ImpactEstimate(
            temporary_impact=weighted_temporary,
            permanent_impact=weighted_permanent,
            total_impact=total_impact,
            impact_bps=impact_bps,
            confidence=weighted_confidence,
            model_used=ImpactModel.ADAPTIVE,
            market_regime=regime,
            estimated_at=time.time()
        )
    
    async def _single_model_estimate(
        self,
        model: ImpactModel,
        quantity: float,
        side: str,
        market_data: MarketData,
        params: ImpactParameters,
        regime: MarketRegime
    ) -> ImpactEstimate:
        """
        Calculate impact using a single model.
        """
        
        # Base calculations
        notional = quantity * market_data.price
        participation_rate = quantity / market_data.volume_1h if market_data.volume_1h > 0 else 0.1
        
        # Apply regime multiplier
        regime_multiplier = params.regime_multipliers.get(regime, 1.0)
        
        if model == ImpactModel.LINEAR:
            temporary_impact = params.linear_coefficient * notional * regime_multiplier
            permanent_impact = temporary_impact * 0.3
            confidence = 0.7
            
        elif model == ImpactModel.SQUARE_ROOT:
            temporary_impact = params.sqrt_coefficient * (notional ** params.sqrt_exponent) * regime_multiplier
            permanent_impact = temporary_impact * 0.4
            confidence = 0.8
            
        elif model == ImpactModel.ALMGREN_CHRISS:
            # Almgren-Chriss model
            sigma = params.volatility
            eta = params.temporary_impact
            gamma = params.permanent_impact
            
            temporary_impact = eta * quantity * regime_multiplier
            permanent_impact = gamma * quantity * regime_multiplier
            confidence = 0.9
            
        elif model == ImpactModel.BARRA:
            # Barra model
            alpha = params.barra_alpha
            beta = params.barra_beta
            
            temporary_impact = alpha * (quantity ** beta) * regime_multiplier
            permanent_impact = temporary_impact * 0.5
            confidence = 0.75
            
        else:
            raise ValueError(f"Unsupported impact model: {model}")
        
        # Adjust for side (buy orders typically have higher impact)
        side_multiplier = 1.1 if side.lower() == "buy" else 1.0
        temporary_impact *= side_multiplier
        permanent_impact *= side_multiplier
        
        total_impact = temporary_impact + permanent_impact
        impact_bps = (total_impact / market_data.price) * 10000
        
        return ImpactEstimate(
            temporary_impact=temporary_impact,
            permanent_impact=permanent_impact,
            total_impact=total_impact,
            impact_bps=impact_bps,
            confidence=confidence,
            model_used=model,
            market_regime=regime,
            estimated_at=time.time()
        )
    
    def _detect_market_regime(self, market_data: MarketData) -> MarketRegime:
        """
        Detect current market regime based on market data.
        """
        
        # Volatility-based regime detection
        if market_data.volatility > 0.05:  # 5% volatility
            return MarketRegime.VOLATILE
        
        # Liquidity-based regime detection
        if market_data.volume_1h < market_data.volume_24h * 0.02:  # Less than 2% of daily volume
            return MarketRegime.ILLIQUID
        
        # Spread-based regime detection
        spread_bps = (market_data.spread / market_data.price) * 10000
        if spread_bps > 50:  # Wide spread
            return MarketRegime.ILLIQUID
        
        # Trend detection (simplified)
        # In production, would use more sophisticated trend detection
        return MarketRegime.NORMAL
    
    def optimize_execution_schedule(
        self,
        symbol: str,
        total_quantity: float,
        side: str,
        duration_hours: float,
        market_data: MarketData,
        max_participation_rate: float = 0.1
    ) -> List[Tuple[float, float]]:
        """
        Optimize execution schedule to minimize market impact.
        """
        
        def impact_function(schedule):
            """Objective function: total market impact."""
            total_impact = 0.0
            
            for i, quantity in enumerate(schedule):
                if quantity <= 0:
                    continue
                
                # Time-based market data adjustment (simplified)
                time_factor = 1.0 + (i * 0.01)  # Slight increase over time
                adjusted_market_data = MarketData(
                    symbol=market_data.symbol,
                    price=market_data.price * time_factor,
                    bid=market_data.bid * time_factor,
                    ask=market_data.ask * time_factor,
                    spread=market_data.spread,
                    volume_1m=market_data.volume_1m,
                    volume_1h=market_data.volume_1h,
                    volume_24h=market_data.volume_24h,
                    volatility=market_data.volatility,
                    timestamp=market_data.timestamp + i * 3600
                )
                
                # Estimate impact for this slice
                params = self.parameters.get(symbol, ImpactParameters())
                regime = self._detect_market_regime(adjusted_market_data)
                
                # Use square root model for optimization
                notional = quantity * adjusted_market_data.price
                impact = params.sqrt_coefficient * (notional ** params.sqrt_exponent)
                
                total_impact += impact
            
            return total_impact
        
        # Constraints
        def quantity_constraint(schedule):
            return sum(schedule) - total_quantity
        
        def participation_constraint(schedule):
            max_slice = max(schedule) if schedule else 0
            max_allowed = market_data.volume_1h * max_participation_rate
            return max_allowed - max_slice
        
        # Initial guess: equal distribution
        num_slices = max(1, int(duration_hours))
        initial_schedule = [total_quantity / num_slices] * num_slices
        
        # Bounds: each slice between 0 and max participation
        max_slice_size = market_data.volume_1h * max_participation_rate
        bounds = [(0, max_slice_size) for _ in range(num_slices)]
        
        # Constraints
        constraints = [
            {"type": "eq", "fun": quantity_constraint},
            {"type": "ineq", "fun": participation_constraint}
        ]
        
        try:
            # Optimize
            result = optimize.minimize(
                impact_function,
                initial_schedule,
                method="SLSQP",
                bounds=bounds,
                constraints=constraints
            )
            
            if result.success:
                optimized_schedule = result.x
                # Convert to time-quantity pairs
                time_schedule = []
                slice_duration = duration_hours / len(optimized_schedule)
                
                for i, quantity in enumerate(optimized_schedule):
                    if quantity > 0.01:  # Minimum meaningful quantity
                        time_offset = i * slice_duration
                        time_schedule.append((time_offset, quantity))
                
                return time_schedule
            else:
                logger.warning(f"Optimization failed: {result.message}")
                
        except Exception as e:
            logger.error(f"Error in execution optimization: {e}")
        
        # Fallback: equal distribution
        slice_duration = duration_hours / num_slices
        return [(i * slice_duration, total_quantity / num_slices) for i in range(num_slices)]
    
    def calibrate_model(self, symbol: str, historical_trades: List[Dict]) -> Dict[str, float]:
        """
        Calibrate model parameters based on historical trade data.
        """
        
        if not historical_trades:
            return {"status": "no_data"}
        
        # Extract features and targets
        features = []
        targets = []
        
        for trade in historical_trades:
            quantity = trade.get("quantity", 0)
            price = trade.get("price", 0)
            volume = trade.get("market_volume", 1)
            actual_impact = trade.get("market_impact", 0)
            
            if quantity > 0 and price > 0 and actual_impact is not None:
                # Features: [quantity, notional, participation_rate]
                notional = quantity * price
                participation_rate = quantity / volume if volume > 0 else 0
                
                features.append([quantity, notional, participation_rate])
                targets.append(actual_impact)
        
        if len(features) < 10:  # Need minimum data for calibration
            return {"status": "insufficient_data"}
        
        features = np.array(features)
        targets = np.array(targets)
        
        # Simple linear regression for calibration
        try:
            from sklearn.linear_model import LinearRegression
            
            model = LinearRegression()
            model.fit(features, targets)
            
            # Update parameters
            if symbol not in self.parameters:
                self.parameters[symbol] = ImpactParameters()
            
            # Update linear coefficient based on calibration
            self.parameters[symbol].linear_coefficient = abs(model.coef_[1])  # Use notional coefficient
            
            # Calculate R-squared
            r_squared = model.score(features, targets)
            
            return {
                "status": "success",
                "r_squared": r_squared,
                "samples": len(features),
                "linear_coefficient": self.parameters[symbol].linear_coefficient
            }
            
        except ImportError:
            logger.warning("sklearn not available for model calibration")
            return {"status": "sklearn_not_available"}
        except Exception as e:
            logger.error(f"Error in model calibration: {e}")
            return {"status": "error", "message": str(e)}
    
    def get_impact_statistics(self, symbol: str) -> Dict[str, Any]:
        """Get impact statistics for a symbol."""
        
        if symbol not in self.historical_impacts:
            return {"status": "no_data"}
        
        impacts = self.historical_impacts[symbol]
        if not impacts:
            return {"status": "no_data"}
        
        impact_bps = [i.impact_bps for i in impacts]
        
        return {
            "symbol": symbol,
            "total_estimates": len(impacts),
            "avg_impact_bps": np.mean(impact_bps),
            "median_impact_bps": np.median(impact_bps),
            "std_impact_bps": np.std(impact_bps),
            "min_impact_bps": np.min(impact_bps),
            "max_impact_bps": np.max(impact_bps),
            "model_usage": {
                model.value: len([i for i in impacts if i.model_used == model])
                for model in ImpactModel
            },
            "regime_distribution": {
                regime.value: len([i for i in impacts if i.market_regime == regime])
                for regime in MarketRegime
            }
        }

# Global market impact model instance
market_impact_model = MarketImpactModel()
