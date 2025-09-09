"""
Advanced Mathematics and Statistics for Quantitative Trading.
Includes probability distributions, hypothesis testing, time series analysis, and optimization.
"""
import numpy as np
import pandas as pd
from scipy import stats, optimize
from scipy.stats import norm, t, chi2, jarque_bera
from typing import Dict, List, Tuple, Optional, Union, Any
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


class ProbabilityDistributions:
    """Advanced probability distributions for risk modeling."""
    
    @staticmethod
    def normal_distribution(data: np.ndarray) -> Dict[str, float]:
        """Fit normal distribution and return parameters."""
        mu, sigma = stats.norm.fit(data)
        return {
            'mean': mu,
            'std': sigma,
            'var': sigma**2,
            'skewness': stats.skew(data),
            'kurtosis': stats.kurtosis(data)
        }
    
    @staticmethod
    def t_distribution(data: np.ndarray) -> Dict[str, float]:
        """Fit t-distribution for heavy-tailed returns."""
        df, loc, scale = stats.t.fit(data)
        return {
            'degrees_freedom': df,
            'location': loc,
            'scale': scale,
            'mean': loc if df > 1 else np.nan,
            'variance': scale**2 * df / (df - 2) if df > 2 else np.nan
        }
    
    @staticmethod
    def garch_volatility(returns: np.ndarray, p: int = 1, q: int = 1) -> Dict[str, Any]:
        """Simple GARCH(p,q) volatility modeling."""
        # Simplified GARCH implementation
        n = len(returns)
        sigma2 = np.zeros(n)
        sigma2[0] = np.var(returns)
        
        # GARCH(1,1) parameters (simplified estimation)
        omega = 0.01
        alpha = 0.1
        beta = 0.85
        
        for t in range(1, n):
            sigma2[t] = omega + alpha * returns[t-1]**2 + beta * sigma2[t-1]
        
        return {
            'conditional_volatility': np.sqrt(sigma2),
            'omega': omega,
            'alpha': alpha,
            'beta': beta,
            'persistence': alpha + beta
        }


class HypothesisTesting:
    """Statistical hypothesis testing for trading strategies."""
    
    @staticmethod
    def normality_test(data: np.ndarray) -> Dict[str, Any]:
        """Test for normality using multiple tests."""
        # Jarque-Bera test
        jb_stat, jb_pvalue = jarque_bera(data)
        
        # Shapiro-Wilk test (for smaller samples)
        if len(data) <= 5000:
            sw_stat, sw_pvalue = stats.shapiro(data)
        else:
            sw_stat, sw_pvalue = np.nan, np.nan
        
        # Kolmogorov-Smirnov test
        ks_stat, ks_pvalue = stats.kstest(data, 'norm', args=(np.mean(data), np.std(data)))
        
        return {
            'jarque_bera': {'statistic': jb_stat, 'p_value': jb_pvalue, 'is_normal': jb_pvalue > 0.05},
            'shapiro_wilk': {'statistic': sw_stat, 'p_value': sw_pvalue, 'is_normal': sw_pvalue > 0.05},
            'kolmogorov_smirnov': {'statistic': ks_stat, 'p_value': ks_pvalue, 'is_normal': ks_pvalue > 0.05}
        }
    
    @staticmethod
    def stationarity_test(data: np.ndarray) -> Dict[str, Any]:
        """Test for stationarity using ADF test."""
        from statsmodels.tsa.stattools import adfuller
        
        result = adfuller(data)
        return {
            'adf_statistic': result[0],
            'p_value': result[1],
            'critical_values': result[4],
            'is_stationary': result[1] < 0.05,
            'interpretation': 'Stationary' if result[1] < 0.05 else 'Non-stationary'
        }
    
    @staticmethod
    def cointegration_test(series1: np.ndarray, series2: np.ndarray) -> Dict[str, Any]:
        """Test for cointegration between two time series."""
        from statsmodels.tsa.stattools import coint
        
        coint_stat, p_value, critical_values = coint(series1, series2)
        return {
            'cointegration_statistic': coint_stat,
            'p_value': p_value,
            'critical_values': critical_values,
            'is_cointegrated': p_value < 0.05
        }


class TimeSeriesAnalysis:
    """Advanced time series analysis for financial data."""
    
    @staticmethod
    def autocorrelation_analysis(data: np.ndarray, max_lags: int = 20) -> Dict[str, Any]:
        """Compute autocorrelation and partial autocorrelation."""
        from statsmodels.tsa.stattools import acf, pacf
        
        acf_values = acf(data, nlags=max_lags, fft=True)
        pacf_values = pacf(data, nlags=max_lags)
        
        return {
            'autocorrelation': acf_values,
            'partial_autocorrelation': pacf_values,
            'ljung_box_test': TimeSeriesAnalysis.ljung_box_test(data)
        }
    
    @staticmethod
    def ljung_box_test(data: np.ndarray, lags: int = 10) -> Dict[str, Any]:
        """Ljung-Box test for serial correlation."""
        from statsmodels.stats.diagnostic import acorr_ljungbox
        
        result = acorr_ljungbox(data, lags=lags, return_df=True)
        return {
            'statistics': result['lb_stat'].values,
            'p_values': result['lb_pvalue'].values,
            'has_serial_correlation': any(result['lb_pvalue'] < 0.05)
        }
    
    @staticmethod
    def seasonal_decomposition(data: pd.Series, period: int = 252) -> Dict[str, pd.Series]:
        """Seasonal decomposition of time series."""
        from statsmodels.tsa.seasonal import seasonal_decompose
        
        decomposition = seasonal_decompose(data, model='additive', period=period)
        return {
            'trend': decomposition.trend,
            'seasonal': decomposition.seasonal,
            'residual': decomposition.resid,
            'observed': decomposition.observed
        }


class RiskMetrics:
    """Advanced risk metrics and calculations."""
    
    @staticmethod
    def value_at_risk(returns: np.ndarray, confidence_level: float = 0.05) -> Dict[str, float]:
        """Calculate Value at Risk using multiple methods."""
        # Historical VaR
        historical_var = np.percentile(returns, confidence_level * 100)
        
        # Parametric VaR (assuming normal distribution)
        mu, sigma = np.mean(returns), np.std(returns)
        parametric_var = norm.ppf(confidence_level, mu, sigma)
        
        # Modified VaR (Cornish-Fisher expansion)
        skewness = stats.skew(returns)
        kurtosis = stats.kurtosis(returns)
        z_score = norm.ppf(confidence_level)
        modified_z = z_score + (z_score**2 - 1) * skewness / 6 + (z_score**3 - 3*z_score) * kurtosis / 24
        modified_var = mu + sigma * modified_z
        
        return {
            'historical_var': historical_var,
            'parametric_var': parametric_var,
            'modified_var': modified_var,
            'confidence_level': confidence_level
        }
    
    @staticmethod
    def expected_shortfall(returns: np.ndarray, confidence_level: float = 0.05) -> float:
        """Calculate Expected Shortfall (Conditional VaR)."""
        var = np.percentile(returns, confidence_level * 100)
        return np.mean(returns[returns <= var])
    
    @staticmethod
    def maximum_drawdown(prices: np.ndarray) -> Dict[str, float]:
        """Calculate maximum drawdown and related metrics."""
        cumulative = np.cumprod(1 + prices) if np.all(prices > -1) else np.cumsum(prices)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / running_max
        
        max_dd = np.min(drawdown)
        max_dd_idx = np.argmin(drawdown)
        
        # Find peak before max drawdown
        peak_idx = np.argmax(running_max[:max_dd_idx+1])
        
        return {
            'max_drawdown': max_dd,
            'max_drawdown_duration': max_dd_idx - peak_idx,
            'drawdown_series': drawdown,
            'peak_index': peak_idx,
            'trough_index': max_dd_idx
        }
    
    @staticmethod
    def sharpe_ratio(returns: np.ndarray, risk_free_rate: float = 0.02) -> float:
        """Calculate Sharpe ratio."""
        excess_returns = returns - risk_free_rate / 252  # Daily risk-free rate
        return np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252)
    
    @staticmethod
    def sortino_ratio(returns: np.ndarray, risk_free_rate: float = 0.02) -> float:
        """Calculate Sortino ratio (downside deviation)."""
        excess_returns = returns - risk_free_rate / 252
        downside_returns = excess_returns[excess_returns < 0]
        downside_deviation = np.std(downside_returns) if len(downside_returns) > 0 else 0
        return np.mean(excess_returns) / downside_deviation * np.sqrt(252) if downside_deviation > 0 else 0


class OptimizationAlgorithms:
    """Portfolio optimization and mathematical optimization algorithms."""

    @staticmethod
    def mean_variance_optimization(returns: np.ndarray, target_return: Optional[float] = None) -> Dict[str, Any]:
        """Modern Portfolio Theory mean-variance optimization."""
        n_assets = returns.shape[1]
        mean_returns = np.mean(returns, axis=0)
        cov_matrix = np.cov(returns.T)

        # Objective function: minimize portfolio variance
        def objective(weights):
            return np.dot(weights.T, np.dot(cov_matrix, weights))

        # Constraints
        constraints = [{'type': 'eq', 'fun': lambda x: np.sum(x) - 1}]  # Weights sum to 1

        if target_return is not None:
            constraints.append({'type': 'eq', 'fun': lambda x: np.dot(x, mean_returns) - target_return})

        # Bounds (no short selling)
        bounds = tuple((0, 1) for _ in range(n_assets))

        # Initial guess
        x0 = np.array([1/n_assets] * n_assets)

        # Optimize
        result = optimize.minimize(objective, x0, method='SLSQP', bounds=bounds, constraints=constraints)

        if result.success:
            optimal_weights = result.x
            portfolio_return = np.dot(optimal_weights, mean_returns)
            portfolio_variance = objective(optimal_weights)
            portfolio_volatility = np.sqrt(portfolio_variance)

            return {
                'optimal_weights': optimal_weights,
                'expected_return': portfolio_return,
                'volatility': portfolio_volatility,
                'sharpe_ratio': portfolio_return / portfolio_volatility if portfolio_volatility > 0 else 0,
                'success': True
            }
        else:
            return {'success': False, 'message': result.message}

    @staticmethod
    def risk_parity_optimization(returns: np.ndarray) -> Dict[str, Any]:
        """Risk parity portfolio optimization."""
        n_assets = returns.shape[1]
        cov_matrix = np.cov(returns.T)

        # Risk parity objective: minimize sum of squared risk contributions
        def risk_parity_objective(weights):
            portfolio_vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
            marginal_contrib = np.dot(cov_matrix, weights) / portfolio_vol
            contrib = weights * marginal_contrib
            target_contrib = portfolio_vol / n_assets
            return np.sum((contrib - target_contrib) ** 2)

        # Constraints
        constraints = [{'type': 'eq', 'fun': lambda x: np.sum(x) - 1}]
        bounds = tuple((0.001, 1) for _ in range(n_assets))  # Small minimum to avoid division by zero

        # Initial guess
        x0 = np.array([1/n_assets] * n_assets)

        # Optimize
        result = optimize.minimize(risk_parity_objective, x0, method='SLSQP', bounds=bounds, constraints=constraints)

        if result.success:
            optimal_weights = result.x
            portfolio_return = np.dot(optimal_weights, np.mean(returns, axis=0))
            portfolio_variance = np.dot(optimal_weights.T, np.dot(cov_matrix, optimal_weights))
            portfolio_volatility = np.sqrt(portfolio_variance)

            return {
                'optimal_weights': optimal_weights,
                'expected_return': portfolio_return,
                'volatility': portfolio_volatility,
                'sharpe_ratio': portfolio_return / portfolio_volatility if portfolio_volatility > 0 else 0,
                'success': True
            }
        else:
            return {'success': False, 'message': result.message}

    @staticmethod
    def maximum_diversification_optimization(returns: np.ndarray) -> Dict[str, Any]:
        """Maximum diversification portfolio optimization."""
        n_assets = returns.shape[1]
        mean_returns = np.mean(returns, axis=0)
        cov_matrix = np.cov(returns.T)
        volatilities = np.sqrt(np.diag(cov_matrix))

        # Objective: maximize diversification ratio
        def diversification_objective(weights):
            portfolio_vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
            weighted_avg_vol = np.dot(weights, volatilities)
            return -weighted_avg_vol / portfolio_vol  # Negative for maximization

        # Constraints
        constraints = [{'type': 'eq', 'fun': lambda x: np.sum(x) - 1}]
        bounds = tuple((0, 1) for _ in range(n_assets))

        # Initial guess
        x0 = np.array([1/n_assets] * n_assets)

        # Optimize
        result = optimize.minimize(diversification_objective, x0, method='SLSQP', bounds=bounds, constraints=constraints)

        if result.success:
            optimal_weights = result.x
            portfolio_return = np.dot(optimal_weights, mean_returns)
            portfolio_variance = np.dot(optimal_weights.T, np.dot(cov_matrix, optimal_weights))
            portfolio_volatility = np.sqrt(portfolio_variance)

            return {
                'optimal_weights': optimal_weights,
                'expected_return': portfolio_return,
                'volatility': portfolio_volatility,
                'sharpe_ratio': portfolio_return / portfolio_volatility if portfolio_volatility > 0 else 0,
                'diversification_ratio': np.dot(optimal_weights, volatilities) / portfolio_volatility,
                'success': True
            }
        else:
            return {'success': False, 'message': result.message}
    
    @staticmethod
    def kelly_criterion(win_rate: float, avg_win: float, avg_loss: float) -> Dict[str, float]:
        """Calculate optimal position size using Kelly Criterion."""
        if avg_loss <= 0:
            return {'kelly_fraction': 0, 'error': 'Average loss must be positive'}
        
        win_loss_ratio = avg_win / avg_loss
        kelly_fraction = win_rate - (1 - win_rate) / win_loss_ratio
        
        # Apply fractional Kelly for safety
        conservative_kelly = kelly_fraction * 0.25  # Quarter Kelly
        
        return {
            'kelly_fraction': kelly_fraction,
            'conservative_kelly': conservative_kelly,
            'win_rate': win_rate,
            'win_loss_ratio': win_loss_ratio,
            'recommended_fraction': max(0, min(conservative_kelly, 0.2))  # Cap at 20%
        }


class QuantMath:
    """Main quantitative mathematics class combining all components."""
    
    def __init__(self):
        self.distributions = ProbabilityDistributions()
        self.hypothesis_testing = HypothesisTesting()
        self.time_series = TimeSeriesAnalysis()
        self.risk_metrics = RiskMetrics()
        self.optimization = OptimizationAlgorithms()
    
    def comprehensive_analysis(self, returns: np.ndarray) -> Dict[str, Any]:
        """Perform comprehensive quantitative analysis on return series."""
        try:
            analysis = {
                'basic_stats': {
                    'mean': np.mean(returns),
                    'std': np.std(returns),
                    'skewness': stats.skew(returns),
                    'kurtosis': stats.kurtosis(returns),
                    'min': np.min(returns),
                    'max': np.max(returns)
                },
                'distributions': self.distributions.normal_distribution(returns),
                'normality_tests': self.hypothesis_testing.normality_test(returns),
                'stationarity': self.hypothesis_testing.stationarity_test(returns),
                'risk_metrics': {
                    'var_95': self.risk_metrics.value_at_risk(returns, 0.05),
                    'var_99': self.risk_metrics.value_at_risk(returns, 0.01),
                    'expected_shortfall': self.risk_metrics.expected_shortfall(returns),
                    'sharpe_ratio': self.risk_metrics.sharpe_ratio(returns),
                    'sortino_ratio': self.risk_metrics.sortino_ratio(returns)
                }
            }
            
            logger.info("Comprehensive quantitative analysis completed")
            return analysis
            
        except Exception as e:
            logger.error(f"Error in comprehensive analysis: {e}")
            return {'error': str(e)}


# Global instance
quant_math = QuantMath()
