"""
Quantitative Trading API endpoints for advanced mathematical analysis and backtesting.
"""
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
import pandas as pd
import numpy as np
import io
import json

from app.core.database import get_db
from app.services.env_auth_service import get_current_user
from app.quant.mathematics import quant_math
from app.quant.backtesting import BacktestEngine, BacktestConfig, example_moving_average_strategy
from app.quant.alpha_factors import alpha_engine
from app.quant.machine_learning import ml_engine, advanced_ml_engine
from app.quant.reinforcement_learning import rl_engine
from app.quant.neural_networks import nn_engine
from app.quant.sentiment_analysis import sentiment_engine, SampleDataGenerator
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()


# Pydantic Models
class QuantAnalysisRequest(BaseModel):
    returns: List[float] = Field(..., description="Return series for analysis")
    analysis_type: str = Field(default="comprehensive", description="Type of analysis to perform")


class BacktestRequest(BaseModel):
    strategy_name: str = Field(..., description="Name of the strategy to backtest")
    initial_capital: float = Field(default=100000.0, ge=1000)
    commission_rate: float = Field(default=0.001, ge=0, le=0.1)
    slippage_rate: float = Field(default=0.0005, ge=0, le=0.01)
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class AlphaFactorRequest(BaseModel):
    symbols: List[str] = Field(..., description="List of symbols to analyze")
    factor_types: List[str] = Field(default=["momentum", "mean_reversion", "volatility"], 
                                   description="Types of factors to calculate")
    lookback_period: int = Field(default=20, ge=5, le=252)


class PortfolioOptimizationRequest(BaseModel):
    symbols: List[str] = Field(..., description="List of symbols for optimization")
    target_return: Optional[float] = Field(None, description="Target portfolio return")
    optimization_method: str = Field(default="mean_variance", description="Optimization method")


class MLPipelineRequest(BaseModel):
    target_symbol: str = Field(..., description="Symbol to predict")
    symbols: List[str] = Field(..., description="List of symbols for feature generation")
    prediction_horizon: int = Field(default=5, ge=1, le=30, description="Days ahead to predict")
    include_anomaly_detection: bool = Field(default=True, description="Include anomaly detection")
    include_dimensionality_reduction: bool = Field(default=True, description="Include PCA analysis")


@router.post("/analysis/comprehensive")
async def comprehensive_quantitative_analysis(
    request: QuantAnalysisRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Perform comprehensive quantitative analysis on return series."""
    try:
        returns = np.array(request.returns)
        
        if len(returns) < 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient data points for analysis (minimum 10 required)"
            )
        
        # Perform comprehensive analysis
        analysis = quant_math.comprehensive_analysis(returns)
        
        return {
            "analysis": analysis,
            "data_points": len(returns),
            "analysis_type": request.analysis_type,
            "message": "Comprehensive quantitative analysis completed"
        }
        
    except Exception as e:
        logger.error(f"Error in quantitative analysis: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analysis failed: {str(e)}"
        )


@router.post("/analysis/risk-metrics")
async def calculate_risk_metrics(
    request: QuantAnalysisRequest,
    confidence_levels: List[float] = [0.01, 0.05, 0.1],
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Calculate advanced risk metrics."""
    try:
        returns = np.array(request.returns)
        
        risk_metrics = {}
        
        # Calculate VaR at different confidence levels
        for confidence in confidence_levels:
            var_results = quant_math.risk_metrics.value_at_risk(returns, confidence)
            risk_metrics[f"var_{int(confidence*100)}"] = var_results
            
            # Expected Shortfall
            es = quant_math.risk_metrics.expected_shortfall(returns, confidence)
            risk_metrics[f"expected_shortfall_{int(confidence*100)}"] = es
        
        # Additional risk metrics
        risk_metrics["sharpe_ratio"] = quant_math.risk_metrics.sharpe_ratio(returns)
        risk_metrics["sortino_ratio"] = quant_math.risk_metrics.sortino_ratio(returns)
        
        # Maximum drawdown (convert returns to prices first)
        cumulative_returns = np.cumprod(1 + returns)
        max_dd = quant_math.risk_metrics.maximum_drawdown(returns)
        risk_metrics["maximum_drawdown"] = max_dd
        
        return {
            "risk_metrics": risk_metrics,
            "confidence_levels": confidence_levels,
            "message": "Risk metrics calculated successfully"
        }
        
    except Exception as e:
        logger.error(f"Error calculating risk metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Risk metrics calculation failed: {str(e)}"
        )


@router.post("/backtesting/run")
async def run_backtest(
    request: BacktestRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Run a backtest with specified parameters."""
    try:
        # Create backtest configuration
        config = BacktestConfig(
            initial_capital=request.initial_capital,
            commission_rate=request.commission_rate,
            slippage_rate=request.slippage_rate
        )
        
        # Initialize backtest engine
        engine = BacktestEngine(config)
        
        # Generate sample market data for demonstration
        # In production, this would come from your database
        dates = pd.date_range(start='2023-01-01', end='2024-01-01', freq='D')
        np.random.seed(42)  # For reproducible results
        
        # Generate synthetic price data
        symbols = ['BTCUSDT', 'ETHUSDT', 'ADAUSDT']
        market_data = pd.DataFrame(index=dates)
        
        for symbol in symbols:
            # Generate random walk with drift
            returns = np.random.normal(0.0005, 0.02, len(dates))  # Daily returns
            prices = 100 * np.cumprod(1 + returns)  # Starting at $100
            market_data[symbol] = prices
        
        # Run backtest with example strategy
        if request.strategy_name == "moving_average":
            results = engine.run_backtest(example_moving_average_strategy, market_data)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown strategy: {request.strategy_name}"
            )
        
        # Add additional backtest information
        results.update({
            "strategy_name": request.strategy_name,
            "backtest_period": f"{dates[0].date()} to {dates[-1].date()}",
            "symbols_traded": symbols,
            "config": {
                "initial_capital": config.initial_capital,
                "commission_rate": config.commission_rate,
                "slippage_rate": config.slippage_rate
            }
        })
        
        return {
            "backtest_results": results,
            "message": "Backtest completed successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error running backtest: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Backtest failed: {str(e)}"
        )


@router.post("/alpha-factors/calculate")
async def calculate_alpha_factors(
    request: AlphaFactorRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Calculate alpha factors for given symbols."""
    try:
        # Generate sample price data for demonstration
        # In production, this would come from your database
        dates = pd.date_range(start='2023-01-01', end='2024-01-01', freq='D')
        np.random.seed(42)
        
        price_data = pd.DataFrame(index=dates)
        for symbol in request.symbols:
            returns = np.random.normal(0.0005, 0.02, len(dates))
            prices = 100 * np.cumprod(1 + returns)
            price_data[symbol] = prices
        
        # Calculate all factors
        factor_scores = alpha_engine.calculate_all_factors(price_data)
        
        # Create composite signal
        composite_signal = alpha_engine.create_composite_signal(factor_scores)
        
        # Generate trading signals
        trading_signals = alpha_engine.generate_trading_signals(composite_signal)
        
        # Convert to serializable format
        results = {
            "factor_scores": factor_scores.to_dict(),
            "composite_signal": composite_signal.to_dict(),
            "trading_signals": trading_signals.to_dict(),
            "symbols": request.symbols,
            "factor_types": list(factor_scores.columns),
            "calculation_date": dates[-1].isoformat()
        }
        
        return {
            "alpha_factors": results,
            "message": "Alpha factors calculated successfully"
        }
        
    except Exception as e:
        logger.error(f"Error calculating alpha factors: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Alpha factor calculation failed: {str(e)}"
        )


@router.post("/optimization/portfolio")
async def optimize_portfolio(
    request: PortfolioOptimizationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Optimize portfolio allocation using modern portfolio theory."""
    try:
        # Generate sample return data for demonstration
        np.random.seed(42)
        n_days = 252  # One year of data
        n_assets = len(request.symbols)
        
        # Generate correlated returns
        correlation_matrix = np.random.uniform(0.1, 0.7, (n_assets, n_assets))
        correlation_matrix = (correlation_matrix + correlation_matrix.T) / 2
        np.fill_diagonal(correlation_matrix, 1.0)
        
        # Generate returns with specified correlation structure
        returns = np.random.multivariate_normal(
            mean=[0.0005] * n_assets,  # Daily expected returns
            cov=correlation_matrix * 0.02**2,  # Covariance matrix
            size=n_days
        )
        
        # Perform mean-variance optimization
        optimization_result = quant_math.optimization.mean_variance_optimization(
            returns, target_return=request.target_return
        )
        
        if optimization_result.get('success'):
            # Calculate portfolio metrics
            portfolio_return = optimization_result['expected_return'] * 252  # Annualized
            portfolio_volatility = optimization_result['volatility'] * np.sqrt(252)  # Annualized
            
            # Create allocation dictionary
            allocation = {
                symbol: float(weight) 
                for symbol, weight in zip(request.symbols, optimization_result['optimal_weights'])
            }
            
            results = {
                "allocation": allocation,
                "expected_annual_return": portfolio_return,
                "annual_volatility": portfolio_volatility,
                "sharpe_ratio": optimization_result['sharpe_ratio'],
                "optimization_method": request.optimization_method,
                "target_return": request.target_return
            }
            
            return {
                "optimization_results": results,
                "message": "Portfolio optimization completed successfully"
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Optimization failed: {optimization_result.get('message', 'Unknown error')}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in portfolio optimization: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Portfolio optimization failed: {str(e)}"
        )


@router.post("/kelly-criterion")
async def calculate_kelly_criterion(
    win_rate: float = Query(..., ge=0, le=1, description="Win rate (0-1)"),
    avg_win: float = Query(..., gt=0, description="Average winning trade amount"),
    avg_loss: float = Query(..., gt=0, description="Average losing trade amount"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Calculate optimal position size using Kelly Criterion."""
    try:
        kelly_result = quant_math.optimization.kelly_criterion(win_rate, avg_win, avg_loss)
        
        return {
            "kelly_results": kelly_result,
            "interpretation": {
                "full_kelly": "Use with extreme caution - high risk",
                "quarter_kelly": "Conservative approach - recommended",
                "recommended": "Capped at 20% for safety"
            },
            "message": "Kelly Criterion calculated successfully"
        }
        
    except Exception as e:
        logger.error(f"Error calculating Kelly Criterion: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Kelly Criterion calculation failed: {str(e)}"
        )


@router.get("/strategies/available")
async def get_available_strategies(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get list of available backtesting strategies."""
    strategies = {
        "moving_average": {
            "name": "Moving Average Crossover",
            "description": "Simple moving average crossover strategy",
            "parameters": {
                "short_period": 10,
                "long_period": 50
            },
            "suitable_for": ["trending markets", "medium-term trading"]
        }
    }
    
    return {
        "strategies": strategies,
        "message": "Available strategies retrieved successfully"
    }


@router.get("/factors/available")
async def get_available_factors(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get list of available alpha factors."""
    factors = {
        factor_name: {
            "name": factor_name,
            "description": f"Alpha factor: {factor_name}",
            "category": factor_name.split('_')[0] if '_' in factor_name else "technical"
        }
        for factor_name in alpha_engine.factors.keys()
    }
    
    return {
        "factors": factors,
        "total_factors": len(factors),
        "message": "Available alpha factors retrieved successfully"
    }


@router.post("/upload/price-data")
async def upload_price_data(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Upload price data for analysis (CSV format expected)."""
    try:
        if not file.filename.endswith('.csv'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only CSV files are supported"
            )
        
        # Read CSV data
        contents = await file.read()
        df = pd.read_csv(io.StringIO(contents.decode('utf-8')))
        
        # Basic validation
        if df.empty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty"
            )
        
        # Return basic statistics about the uploaded data
        return {
            "file_info": {
                "filename": file.filename,
                "rows": len(df),
                "columns": list(df.columns),
                "date_range": {
                    "start": str(df.index[0]) if not df.index.empty else "N/A",
                    "end": str(df.index[-1]) if not df.index.empty else "N/A"
                } if hasattr(df.index, '__getitem__') else "N/A"
            },
            "preview": df.head().to_dict(),
            "message": "Price data uploaded successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading price data: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"File upload failed: {str(e)}"
        )


@router.post("/ml/pipeline")
async def run_ml_pipeline(
    request: MLPipelineRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Run complete machine learning pipeline for trading signal generation."""
    try:
        # Generate sample price data for demonstration
        dates = pd.date_range(start='2023-01-01', end='2024-01-01', freq='D')
        np.random.seed(42)

        price_data = pd.DataFrame(index=dates)
        for symbol in request.symbols:
            returns = np.random.normal(0.0005, 0.02, len(dates))
            prices = 100 * np.cumprod(1 + returns)
            price_data[symbol] = prices

        # Run ML pipeline
        results = ml_engine.full_ml_pipeline(
            price_data=price_data,
            target_symbol=request.target_symbol,
            prediction_horizon=request.prediction_horizon
        )

        return {
            "ml_pipeline_results": results,
            "request_parameters": {
                "target_symbol": request.target_symbol,
                "symbols": request.symbols,
                "prediction_horizon": request.prediction_horizon
            },
            "message": "Machine learning pipeline completed successfully"
        }

    except Exception as e:
        logger.error(f"Error running ML pipeline: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"ML pipeline failed: {str(e)}"
        )


class AnomalyDetectionRequest(BaseModel):
    returns: List[float] = Field(..., description="Return series for anomaly detection")
    method: str = Field(default="isolation_forest", description="Anomaly detection method")
    contamination: float = Field(default=0.1, ge=0.01, le=0.5, description="Expected contamination rate")


class RLTrainingRequest(BaseModel):
    symbols: List[str] = Field(..., description="List of symbols for RL training")
    episodes: int = Field(default=500, ge=100, le=2000, description="Number of training episodes")
    learning_rate: float = Field(default=0.001, ge=0.0001, le=0.1, description="Learning rate")
    epsilon_decay: float = Field(default=0.995, ge=0.9, le=0.999, description="Epsilon decay rate")


class NeuralNetworkRequest(BaseModel):
    target_symbol: str = Field(..., description="Symbol to predict")
    symbols: List[str] = Field(..., description="List of symbols for feature generation")
    sequence_length: int = Field(default=60, ge=10, le=200, description="Sequence length for time series")
    prediction_horizon: int = Field(default=1, ge=1, le=30, description="Days ahead to predict")
    model_types: List[str] = Field(default=["feedforward", "lstm"], description="Types of models to train")


class SentimentAnalysisRequest(BaseModel):
    symbols: List[str] = Field(..., description="List of symbols for sentiment analysis")
    include_news: bool = Field(default=True, description="Include news sentiment")
    include_social: bool = Field(default=True, description="Include social media sentiment")
    days_back: int = Field(default=30, ge=1, le=365, description="Days of historical data")


@router.post("/ml/anomaly-detection")
async def detect_anomalies(
    request: AnomalyDetectionRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Detect anomalies in financial time series."""
    try:
        returns_series = pd.Series(request.returns)

        if request.method == "isolation_forest":
            # Use isolation forest
            data_df = pd.DataFrame({'returns': returns_series})
            results = ml_engine.anomaly_detection.fit_isolation_forest(data_df, request.contamination)
        elif request.method == "statistical":
            # Use statistical methods
            results = ml_engine.anomaly_detection.detect_statistical_anomalies(returns_series)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown anomaly detection method: {request.method}"
            )

        return {
            "anomaly_detection_results": results,
            "method": request.method,
            "data_points": len(request.returns),
            "message": "Anomaly detection completed successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in anomaly detection: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Anomaly detection failed: {str(e)}"
        )


@router.post("/optimization/advanced")
async def advanced_portfolio_optimization(
    request: PortfolioOptimizationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Advanced portfolio optimization with multiple methods."""
    try:
        # Generate sample return data
        np.random.seed(42)
        n_days = 252
        n_assets = len(request.symbols)

        # Generate correlated returns
        correlation_matrix = np.random.uniform(0.1, 0.7, (n_assets, n_assets))
        correlation_matrix = (correlation_matrix + correlation_matrix.T) / 2
        np.fill_diagonal(correlation_matrix, 1.0)

        returns = np.random.multivariate_normal(
            mean=[0.0005] * n_assets,
            cov=correlation_matrix * 0.02**2,
            size=n_days
        )

        # Run different optimization methods
        optimization_results = {}

        # Mean-variance optimization
        mv_result = quant_math.optimization.mean_variance_optimization(
            returns, target_return=request.target_return
        )
        if mv_result.get('success'):
            optimization_results['mean_variance'] = {
                'allocation': {symbol: float(weight) for symbol, weight in zip(request.symbols, mv_result['optimal_weights'])},
                'expected_return': mv_result['expected_return'] * 252,
                'volatility': mv_result['volatility'] * np.sqrt(252),
                'sharpe_ratio': mv_result['sharpe_ratio']
            }

        # Risk parity optimization
        rp_result = quant_math.optimization.risk_parity_optimization(returns)
        if rp_result.get('success'):
            optimization_results['risk_parity'] = {
                'allocation': {symbol: float(weight) for symbol, weight in zip(request.symbols, rp_result['optimal_weights'])},
                'expected_return': rp_result['expected_return'] * 252,
                'volatility': rp_result['volatility'] * np.sqrt(252),
                'sharpe_ratio': rp_result['sharpe_ratio']
            }

        # Maximum diversification
        md_result = quant_math.optimization.maximum_diversification_optimization(returns)
        if md_result.get('success'):
            optimization_results['maximum_diversification'] = {
                'allocation': {symbol: float(weight) for symbol, weight in zip(request.symbols, md_result['optimal_weights'])},
                'expected_return': md_result['expected_return'] * 252,
                'volatility': md_result['volatility'] * np.sqrt(252),
                'sharpe_ratio': md_result['sharpe_ratio'],
                'diversification_ratio': md_result['diversification_ratio']
            }

        return {
            "optimization_results": optimization_results,
            "symbols": request.symbols,
            "methods_used": list(optimization_results.keys()),
            "message": "Advanced portfolio optimization completed successfully"
        }

    except Exception as e:
        logger.error(f"Error in advanced portfolio optimization: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Advanced portfolio optimization failed: {str(e)}"
        )


@router.post("/ml/advanced-pipeline")
async def run_advanced_ml_pipeline(
    request: MLPipelineRequest,
    use_feature_selection: bool = Query(default=True, description="Use advanced feature selection"),
    create_ensemble: bool = Query(default=True, description="Create ensemble model"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Run advanced machine learning pipeline with feature selection and ensemble methods."""
    try:
        # Generate sample price data
        dates = pd.date_range(start='2023-01-01', end='2024-01-01', freq='D')
        np.random.seed(42)

        price_data = pd.DataFrame(index=dates)
        for symbol in request.symbols:
            returns = np.random.normal(0.0005, 0.02, len(dates))
            prices = 100 * np.cumprod(1 + returns)
            price_data[symbol] = prices

        # Run advanced ML pipeline
        results = advanced_ml_engine.advanced_ml_pipeline(
            price_data=price_data,
            target_symbol=request.target_symbol,
            prediction_horizon=request.prediction_horizon,
            use_feature_selection=use_feature_selection,
            create_ensemble=create_ensemble
        )

        return {
            "advanced_ml_results": results,
            "request_parameters": {
                "target_symbol": request.target_symbol,
                "symbols": request.symbols,
                "prediction_horizon": request.prediction_horizon,
                "feature_selection": use_feature_selection,
                "ensemble_creation": create_ensemble
            },
            "message": "Advanced machine learning pipeline completed successfully"
        }

    except Exception as e:
        logger.error(f"Error running advanced ML pipeline: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Advanced ML pipeline failed: {str(e)}"
        )


@router.post("/rl/train")
async def train_rl_agent(
    request: RLTrainingRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Train reinforcement learning trading agent."""
    try:
        # Generate sample price data
        dates = pd.date_range(start='2023-01-01', end='2024-01-01', freq='D')
        np.random.seed(42)

        price_data = pd.DataFrame(index=dates)
        for symbol in request.symbols:
            returns = np.random.normal(0.0005, 0.02, len(dates))
            prices = 100 * np.cumprod(1 + returns)
            price_data[symbol] = prices

        # Setup RL environment
        from app.quant.reinforcement_learning import RLConfig
        config = RLConfig(
            learning_rate=request.learning_rate,
            epsilon_decay=request.epsilon_decay
        )
        rl_engine.config = config
        rl_engine.setup_environment(price_data)

        # Train agent
        training_results = rl_engine.train(episodes=request.episodes)

        return {
            "rl_training_results": training_results,
            "request_parameters": {
                "symbols": request.symbols,
                "episodes": request.episodes,
                "learning_rate": request.learning_rate,
                "epsilon_decay": request.epsilon_decay
            },
            "message": "Reinforcement learning training completed successfully"
        }

    except Exception as e:
        logger.error(f"Error training RL agent: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RL training failed: {str(e)}"
        )


@router.post("/rl/evaluate")
async def evaluate_rl_agent(
    symbols: List[str] = Query(..., description="List of symbols for evaluation"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Evaluate trained reinforcement learning agent."""
    try:
        if not rl_engine.agent:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No trained RL agent found. Train an agent first."
            )

        # Generate test data
        dates = pd.date_range(start='2024-01-01', end='2024-06-01', freq='D')
        np.random.seed(123)  # Different seed for test data

        test_data = pd.DataFrame(index=dates)
        for symbol in symbols:
            returns = np.random.normal(0.0003, 0.018, len(dates))
            prices = 100 * np.cumprod(1 + returns)
            test_data[symbol] = prices

        # Evaluate agent
        evaluation_results = rl_engine.evaluate(test_data)

        return {
            "rl_evaluation_results": evaluation_results,
            "test_symbols": symbols,
            "test_period": f"{dates[0].date()} to {dates[-1].date()}",
            "message": "Reinforcement learning evaluation completed successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error evaluating RL agent: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RL evaluation failed: {str(e)}"
        )


@router.post("/neural-networks/train")
async def train_neural_networks(
    request: NeuralNetworkRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Train neural network models for time series prediction."""
    try:
        # Generate sample price data
        dates = pd.date_range(start='2022-01-01', end='2024-01-01', freq='D')
        np.random.seed(42)

        price_data = pd.DataFrame(index=dates)
        for symbol in request.symbols:
            returns = np.random.normal(0.0005, 0.02, len(dates))
            prices = 100 * np.cumprod(1 + returns)
            price_data[symbol] = prices

        # Run neural network pipeline
        results = nn_engine.full_neural_network_pipeline(
            price_data=price_data,
            target_symbol=request.target_symbol,
            sequence_length=request.sequence_length,
            prediction_horizon=request.prediction_horizon
        )

        return {
            "neural_network_results": results,
            "request_parameters": {
                "target_symbol": request.target_symbol,
                "symbols": request.symbols,
                "sequence_length": request.sequence_length,
                "prediction_horizon": request.prediction_horizon,
                "model_types": request.model_types
            },
            "message": "Neural network training completed successfully"
        }

    except Exception as e:
        logger.error(f"Error training neural networks: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Neural network training failed: {str(e)}"
        )


@router.post("/sentiment/analyze")
async def analyze_market_sentiment(
    request: SentimentAnalysisRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Analyze market sentiment from news and social media data."""
    try:
        # Generate sample sentiment data
        sample_generator = SampleDataGenerator()

        sentiment_data = pd.DataFrame()

        if request.include_news:
            news_data = sample_generator.generate_sample_news_data(
                request.symbols, request.days_back
            )
            news_sentiment = sentiment_engine.sentiment_analyzer.analyze_news_batch(news_data)
            sentiment_data = pd.concat([sentiment_data, news_sentiment], ignore_index=True)

        if request.include_social:
            social_data = sample_generator.generate_sample_social_data(
                request.symbols, min(request.days_back, 7)
            )
            social_sentiment = sentiment_engine.process_social_media_data(social_data)
            sentiment_data = pd.concat([sentiment_data, social_sentiment], ignore_index=True)

        # Generate sample price data for psychology indicators
        dates = pd.date_range(start='2023-01-01', end='2024-01-01', freq='D')
        np.random.seed(42)

        price_data = pd.DataFrame(index=dates)
        for symbol in request.symbols:
            returns = np.random.normal(0.0005, 0.02, len(dates))
            prices = 100 * np.cumprod(1 + returns)
            price_data[symbol] = prices

        # Generate alternative data signals
        alt_data_results = sentiment_engine.generate_alternative_data_signals(
            price_data, sentiment_data
        )

        # Calculate summary statistics
        sentiment_summary = {}
        if not sentiment_data.empty:
            sentiment_summary = {
                'total_articles': len(sentiment_data),
                'avg_sentiment': sentiment_data['sentiment_compound'].mean(),
                'sentiment_std': sentiment_data['sentiment_compound'].std(),
                'positive_ratio': (sentiment_data['sentiment_compound'] > 0.1).mean(),
                'negative_ratio': (sentiment_data['sentiment_compound'] < -0.1).mean(),
                'symbols_covered': sentiment_data['symbol'].nunique()
            }

        return {
            "sentiment_analysis_results": alt_data_results,
            "sentiment_summary": sentiment_summary,
            "request_parameters": {
                "symbols": request.symbols,
                "include_news": request.include_news,
                "include_social": request.include_social,
                "days_back": request.days_back
            },
            "message": "Market sentiment analysis completed successfully"
        }

    except Exception as e:
        logger.error(f"Error analyzing market sentiment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Sentiment analysis failed: {str(e)}"
        )
