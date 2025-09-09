"""
Advanced Alpha Factor Design and Signal Generation System.
Custom factor templates for quantitative research and strategy development.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Callable, Any, Union
from abc import ABC, abstractmethod
from dataclasses import dataclass
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


@dataclass
class FactorConfig:
    """Configuration for alpha factors."""
    lookback_period: int = 20
    decay_factor: float = 0.94
    neutralization: bool = True
    winsorize_quantile: float = 0.01
    standardize: bool = True
    min_periods: int = 10


class AlphaFactor(ABC):
    """Base class for alpha factors."""
    
    def __init__(self, name: str, config: FactorConfig = None):
        self.name = name
        self.config = config or FactorConfig()
        
    @abstractmethod
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate the alpha factor values."""
        pass
    
    def preprocess_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """Preprocess data before factor calculation."""
        # Handle missing values
        data = data.fillna(method='ffill').fillna(method='bfill')
        
        # Winsorize extreme values
        if self.config.winsorize_quantile > 0:
            lower = data.quantile(self.config.winsorize_quantile)
            upper = data.quantile(1 - self.config.winsorize_quantile)
            data = data.clip(lower=lower, upper=upper, axis=1)
        
        return data
    
    def postprocess_factor(self, factor: pd.Series) -> pd.Series:
        """Postprocess factor values."""
        # Remove infinite values
        factor = factor.replace([np.inf, -np.inf], np.nan)
        
        # Standardize (z-score)
        if self.config.standardize:
            factor = (factor - factor.mean()) / factor.std()
        
        return factor


class MomentumFactor(AlphaFactor):
    """Momentum-based alpha factors."""
    
    def __init__(self, lookback: int = 20, skip_days: int = 1):
        super().__init__(f"Momentum_{lookback}_{skip_days}")
        self.lookback = lookback
        self.skip_days = skip_days
    
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate momentum factor (price change over lookback period)."""
        if len(data) < self.lookback + self.skip_days:
            return pd.Series(index=data.columns, dtype=float)
        
        # Skip recent days to avoid microstructure noise
        end_price = data.iloc[-(self.skip_days + 1)]
        start_price = data.iloc[-(self.lookback + self.skip_days + 1)]
        
        momentum = (end_price / start_price - 1).fillna(0)
        return self.postprocess_factor(momentum)


class MeanReversionFactor(AlphaFactor):
    """Mean reversion alpha factors."""
    
    def __init__(self, lookback: int = 20):
        super().__init__(f"MeanReversion_{lookback}")
        self.lookback = lookback
    
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate mean reversion factor (deviation from moving average)."""
        if len(data) < self.lookback:
            return pd.Series(index=data.columns, dtype=float)
        
        recent_data = data.tail(self.lookback)
        current_price = recent_data.iloc[-1]
        moving_average = recent_data.mean()
        
        # Negative of price deviation (mean reversion signal)
        mean_reversion = -(current_price / moving_average - 1)
        return self.postprocess_factor(mean_reversion)


class VolatilityFactor(AlphaFactor):
    """Volatility-based alpha factors."""
    
    def __init__(self, lookback: int = 20, factor_type: str = 'realized'):
        super().__init__(f"Volatility_{factor_type}_{lookback}")
        self.lookback = lookback
        self.factor_type = factor_type
    
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate volatility factor."""
        if len(data) < self.lookback:
            return pd.Series(index=data.columns, dtype=float)
        
        recent_data = data.tail(self.lookback)
        returns = recent_data.pct_change().dropna()
        
        if self.factor_type == 'realized':
            # Realized volatility
            volatility = returns.std() * np.sqrt(252)
        elif self.factor_type == 'garch':
            # Simplified GARCH volatility
            volatility = self._calculate_garch_volatility(returns)
        else:
            volatility = returns.std()
        
        # Negative volatility for low-vol factor
        return self.postprocess_factor(-volatility)
    
    def _calculate_garch_volatility(self, returns: pd.DataFrame) -> pd.Series:
        """Simplified GARCH(1,1) volatility calculation."""
        volatility = pd.Series(index=returns.columns, dtype=float)
        
        for symbol in returns.columns:
            ret = returns[symbol].dropna()
            if len(ret) > 10:
                # Simple GARCH(1,1) approximation
                omega, alpha, beta = 0.01, 0.1, 0.85
                var = ret.var()
                
                for r in ret:
                    var = omega + alpha * r**2 + beta * var
                
                volatility[symbol] = np.sqrt(var * 252)
            else:
                volatility[symbol] = 0
        
        return volatility


class ValueFactor(AlphaFactor):
    """Value-based alpha factors (requires fundamental data)."""
    
    def __init__(self, metric: str = 'pe_ratio'):
        super().__init__(f"Value_{metric}")
        self.metric = metric
    
    def calculate(self, data: pd.DataFrame, fundamental_data: pd.DataFrame = None) -> pd.Series:
        """Calculate value factor based on fundamental metrics."""
        if fundamental_data is None:
            # Use price-based proxy for value
            return self._calculate_price_based_value(data)
        
        # Use actual fundamental data
        if self.metric in fundamental_data.columns:
            value_metric = fundamental_data[self.metric].iloc[-1]
            # Invert for value factor (lower P/E = higher value)
            value_factor = -value_metric
            return self.postprocess_factor(value_factor)
        
        return pd.Series(index=data.columns, dtype=float)
    
    def _calculate_price_based_value(self, data: pd.DataFrame) -> pd.Series:
        """Calculate value factor using price-based metrics."""
        if len(data) < 252:  # Need at least 1 year of data
            return pd.Series(index=data.columns, dtype=float)
        
        # Use price relative to long-term average as value proxy
        long_term_avg = data.tail(252).mean()
        current_price = data.iloc[-1]
        
        # Negative of price ratio (lower relative price = higher value)
        value_factor = -(current_price / long_term_avg - 1)
        return self.postprocess_factor(value_factor)


class QualityFactor(AlphaFactor):
    """Quality-based alpha factors."""
    
    def __init__(self, lookback: int = 60):
        super().__init__(f"Quality_{lookback}")
        self.lookback = lookback
    
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate quality factor based on price stability and trend."""
        if len(data) < self.lookback:
            return pd.Series(index=data.columns, dtype=float)
        
        recent_data = data.tail(self.lookback)
        returns = recent_data.pct_change().dropna()
        
        # Quality metrics
        return_stability = -returns.std()  # Lower volatility = higher quality
        trend_consistency = self._calculate_trend_consistency(recent_data)
        
        # Combine metrics
        quality_factor = (return_stability + trend_consistency) / 2
        return self.postprocess_factor(quality_factor)
    
    def _calculate_trend_consistency(self, data: pd.DataFrame) -> pd.Series:
        """Calculate trend consistency metric."""
        trend_consistency = pd.Series(index=data.columns, dtype=float)
        
        for symbol in data.columns:
            prices = data[symbol].dropna()
            if len(prices) > 10:
                # Calculate R-squared of linear trend
                x = np.arange(len(prices))
                correlation = np.corrcoef(x, prices)[0, 1]
                r_squared = correlation ** 2
                trend_consistency[symbol] = r_squared
            else:
                trend_consistency[symbol] = 0
        
        return trend_consistency


class TechnicalFactor(AlphaFactor):
    """Technical analysis based alpha factors."""
    
    def __init__(self, indicator: str = 'rsi', period: int = 14):
        super().__init__(f"Technical_{indicator}_{period}")
        self.indicator = indicator
        self.period = period
    
    def calculate(self, data: pd.DataFrame) -> pd.Series:
        """Calculate technical indicator factor."""
        if len(data) < self.period + 1:
            return pd.Series(index=data.columns, dtype=float)
        
        if self.indicator == 'rsi':
            return self._calculate_rsi_factor(data)
        elif self.indicator == 'macd':
            return self._calculate_macd_factor(data)
        elif self.indicator == 'bollinger':
            return self._calculate_bollinger_factor(data)
        else:
            return pd.Series(index=data.columns, dtype=float)
    
    def _calculate_rsi_factor(self, data: pd.DataFrame) -> pd.Series:
        """Calculate RSI-based factor."""
        rsi_values = pd.Series(index=data.columns, dtype=float)
        
        for symbol in data.columns:
            prices = data[symbol].dropna()
            if len(prices) > self.period:
                delta = prices.diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=self.period).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=self.period).mean()
                
                rs = gain / loss
                rsi = 100 - (100 / (1 + rs))
                
                # Convert RSI to mean-reverting factor
                current_rsi = rsi.iloc[-1]
                if current_rsi > 70:
                    rsi_values[symbol] = -(current_rsi - 70) / 30  # Negative for overbought
                elif current_rsi < 30:
                    rsi_values[symbol] = (30 - current_rsi) / 30   # Positive for oversold
                else:
                    rsi_values[symbol] = 0
            else:
                rsi_values[symbol] = 0
        
        return self.postprocess_factor(rsi_values)
    
    def _calculate_macd_factor(self, data: pd.DataFrame) -> pd.Series:
        """Calculate MACD-based factor."""
        macd_values = pd.Series(index=data.columns, dtype=float)
        
        for symbol in data.columns:
            prices = data[symbol].dropna()
            if len(prices) > 26:
                ema_12 = prices.ewm(span=12).mean()
                ema_26 = prices.ewm(span=26).mean()
                macd_line = ema_12 - ema_26
                signal_line = macd_line.ewm(span=9).mean()
                
                # MACD histogram as factor
                macd_histogram = macd_line - signal_line
                macd_values[symbol] = macd_histogram.iloc[-1]
            else:
                macd_values[symbol] = 0
        
        return self.postprocess_factor(macd_values)
    
    def _calculate_bollinger_factor(self, data: pd.DataFrame) -> pd.Series:
        """Calculate Bollinger Bands based factor."""
        bb_values = pd.Series(index=data.columns, dtype=float)
        
        for symbol in data.columns:
            prices = data[symbol].dropna()
            if len(prices) > self.period:
                sma = prices.rolling(window=self.period).mean()
                std = prices.rolling(window=self.period).std()
                
                upper_band = sma + (2 * std)
                lower_band = sma - (2 * std)
                
                current_price = prices.iloc[-1]
                current_sma = sma.iloc[-1]
                current_upper = upper_band.iloc[-1]
                current_lower = lower_band.iloc[-1]
                
                # Position within bands as factor
                if current_upper != current_lower:
                    bb_position = (current_price - current_sma) / (current_upper - current_lower)
                    bb_values[symbol] = -bb_position  # Mean reversion signal
                else:
                    bb_values[symbol] = 0
            else:
                bb_values[symbol] = 0
        
        return self.postprocess_factor(bb_values)


class AlphaFactorEngine:
    """Main engine for alpha factor research and signal generation."""
    
    def __init__(self):
        self.factors: Dict[str, AlphaFactor] = {}
        self.factor_history: Dict[str, pd.DataFrame] = {}
        
    def register_factor(self, factor: AlphaFactor):
        """Register a new alpha factor."""
        self.factors[factor.name] = factor
        logger.info(f"Registered alpha factor: {factor.name}")
    
    def calculate_all_factors(self, data: pd.DataFrame, 
                            fundamental_data: pd.DataFrame = None) -> pd.DataFrame:
        """Calculate all registered factors."""
        factor_values = {}
        
        for name, factor in self.factors.items():
            try:
                if isinstance(factor, ValueFactor):
                    values = factor.calculate(data, fundamental_data)
                else:
                    values = factor.calculate(data)
                
                factor_values[name] = values
                
            except Exception as e:
                logger.error(f"Error calculating factor {name}: {e}")
                factor_values[name] = pd.Series(index=data.columns, dtype=float)
        
        return pd.DataFrame(factor_values)
    
    def create_composite_signal(self, factor_scores: pd.DataFrame, 
                              weights: Dict[str, float] = None) -> pd.Series:
        """Create composite signal from multiple factors."""
        if weights is None:
            # Equal weights
            weights = {col: 1.0 / len(factor_scores.columns) for col in factor_scores.columns}
        
        # Normalize weights
        total_weight = sum(weights.values())
        normalized_weights = {k: v / total_weight for k, v in weights.items()}
        
        # Calculate weighted composite signal
        composite_signal = pd.Series(0.0, index=factor_scores.index)
        
        for factor_name, weight in normalized_weights.items():
            if factor_name in factor_scores.columns:
                factor_values = factor_scores[factor_name].fillna(0)
                composite_signal += weight * factor_values
        
        return composite_signal
    
    def generate_trading_signals(self, composite_signal: pd.Series, 
                               threshold: float = 1.0) -> pd.Series:
        """Generate trading signals from composite factor scores."""
        signals = pd.Series(0, index=composite_signal.index)  # 0 = hold
        
        # Long signals for high positive scores
        signals[composite_signal > threshold] = 1
        
        # Short signals for high negative scores
        signals[composite_signal < -threshold] = -1
        
        return signals
    
    def backtest_factor(self, factor: AlphaFactor, data: pd.DataFrame, 
                       periods_ahead: int = 5) -> Dict[str, float]:
        """Backtest a single factor's predictive power."""
        try:
            factor_history = []
            return_history = []
            
            # Calculate factor values over time
            for i in range(len(data) - periods_ahead):
                if i < factor.config.lookback_period:
                    continue
                
                # Calculate factor at time t
                historical_data = data.iloc[:i+1]
                factor_values = factor.calculate(historical_data)
                
                # Calculate forward returns
                future_data = data.iloc[i+1:i+1+periods_ahead]
                if len(future_data) == periods_ahead:
                    forward_returns = (future_data.iloc[-1] / future_data.iloc[0] - 1)
                    
                    # Store factor values and forward returns
                    for symbol in factor_values.index:
                        if symbol in forward_returns.index:
                            factor_history.append(factor_values[symbol])
                            return_history.append(forward_returns[symbol])
            
            if len(factor_history) > 10:
                factor_array = np.array(factor_history)
                return_array = np.array(return_history)
                
                # Remove NaN values
                valid_mask = ~(np.isnan(factor_array) | np.isnan(return_array))
                factor_array = factor_array[valid_mask]
                return_array = return_array[valid_mask]
                
                if len(factor_array) > 10:
                    # Calculate correlation and other metrics
                    correlation = np.corrcoef(factor_array, return_array)[0, 1]
                    
                    # Information Coefficient (rank correlation)
                    from scipy.stats import spearmanr
                    ic, ic_pvalue = spearmanr(factor_array, return_array)
                    
                    # Calculate factor performance metrics
                    return {
                        'correlation': correlation,
                        'information_coefficient': ic,
                        'ic_pvalue': ic_pvalue,
                        'factor_mean': np.mean(factor_array),
                        'factor_std': np.std(factor_array),
                        'return_mean': np.mean(return_array),
                        'return_std': np.std(return_array),
                        'observations': len(factor_array)
                    }
            
            return {'error': 'Insufficient data for backtesting'}
            
        except Exception as e:
            logger.error(f"Error backtesting factor {factor.name}: {e}")
            return {'error': str(e)}


# Initialize default factors
def create_default_factors() -> AlphaFactorEngine:
    """Create engine with default alpha factors."""
    engine = AlphaFactorEngine()
    
    # Momentum factors
    engine.register_factor(MomentumFactor(lookback=20, skip_days=1))
    engine.register_factor(MomentumFactor(lookback=60, skip_days=5))
    
    # Mean reversion factors
    engine.register_factor(MeanReversionFactor(lookback=10))
    engine.register_factor(MeanReversionFactor(lookback=30))
    
    # Volatility factors
    engine.register_factor(VolatilityFactor(lookback=20, factor_type='realized'))
    
    # Technical factors
    engine.register_factor(TechnicalFactor(indicator='rsi', period=14))
    engine.register_factor(TechnicalFactor(indicator='macd', period=12))
    
    # Quality factor
    engine.register_factor(QualityFactor(lookback=60))
    
    return engine


# Global instance
alpha_engine = create_default_factors()
