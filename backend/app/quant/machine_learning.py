"""
Machine Learning and AI Components for Quantitative Trading.
Includes prediction models, anomaly detection, and feature engineering.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
from sklearn.ensemble import RandomForestRegressor, IsolationForest, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression, Ridge, Lasso, ElasticNet
from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler
from sklearn.model_selection import train_test_split, cross_val_score, TimeSeriesSplit
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.decomposition import PCA, FastICA
from sklearn.cluster import KMeans, DBSCAN
from sklearn.feature_selection import SelectKBest, f_regression, RFE
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


class FeatureEngineering:
    """Advanced feature engineering for financial time series."""
    
    @staticmethod
    def create_technical_features(data: pd.DataFrame, periods: List[int] = [5, 10, 20, 50]) -> pd.DataFrame:
        """Create technical analysis features."""
        features = pd.DataFrame(index=data.index)
        
        for symbol in data.columns:
            prices = data[symbol]
            
            # Price-based features
            for period in periods:
                # Moving averages
                features[f'{symbol}_sma_{period}'] = prices.rolling(period).mean()
                features[f'{symbol}_ema_{period}'] = prices.ewm(span=period).mean()
                
                # Price ratios
                features[f'{symbol}_price_ratio_{period}'] = prices / features[f'{symbol}_sma_{period}']
                
                # Volatility
                returns = prices.pct_change()
                features[f'{symbol}_volatility_{period}'] = returns.rolling(period).std()
                
                # Momentum
                features[f'{symbol}_momentum_{period}'] = prices.pct_change(period)
                
                # RSI
                delta = prices.diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
                rs = gain / loss
                features[f'{symbol}_rsi_{period}'] = 100 - (100 / (1 + rs))
                
                # Bollinger Bands
                sma = features[f'{symbol}_sma_{period}']
                std = returns.rolling(period).std()
                features[f'{symbol}_bb_upper_{period}'] = sma + (2 * std)
                features[f'{symbol}_bb_lower_{period}'] = sma - (2 * std)
                features[f'{symbol}_bb_position_{period}'] = (prices - sma) / (2 * std)
        
        return features.fillna(method='ffill').fillna(0)
    
    @staticmethod
    def create_market_regime_features(data: pd.DataFrame) -> pd.DataFrame:
        """Create market regime and macro features."""
        features = pd.DataFrame(index=data.index)
        
        # Market-wide features
        market_returns = data.pct_change().mean(axis=1)  # Equal-weighted market return
        
        # Volatility regime
        vol_window = 20
        market_vol = market_returns.rolling(vol_window).std()
        features['market_volatility'] = market_vol
        features['vol_regime'] = (market_vol > market_vol.rolling(252).quantile(0.75)).astype(int)
        
        # Trend regime
        trend_window = 50
        market_trend = market_returns.rolling(trend_window).mean()
        features['market_trend'] = market_trend
        features['trend_regime'] = (market_trend > 0).astype(int)
        
        # Cross-sectional features
        features['cross_sectional_momentum'] = data.pct_change().rank(axis=1).mean(axis=1)
        features['cross_sectional_volatility'] = data.pct_change().rolling(20).std().rank(axis=1).mean(axis=1)
        
        return features.fillna(method='ffill').fillna(0)
    
    @staticmethod
    def create_interaction_features(features: pd.DataFrame, max_interactions: int = 10) -> pd.DataFrame:
        """Create interaction features between top variables."""
        # Select top features by variance
        feature_vars = features.var().sort_values(ascending=False)
        top_features = feature_vars.head(max_interactions).index.tolist()
        
        interaction_features = pd.DataFrame(index=features.index)
        
        # Create pairwise interactions
        for i, feat1 in enumerate(top_features):
            for feat2 in top_features[i+1:]:
                interaction_features[f'{feat1}_x_{feat2}'] = features[feat1] * features[feat2]
        
        return interaction_features


class PredictionModels:
    """Machine learning models for price and return prediction."""
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.feature_importance = {}
    
    def prepare_data(self, features: pd.DataFrame, target: pd.Series, 
                    test_size: float = 0.2, scale_features: bool = True) -> Tuple[np.ndarray, ...]:
        """Prepare data for machine learning."""
        # Remove NaN values
        valid_idx = ~(features.isnull().any(axis=1) | target.isnull())
        X = features[valid_idx].values
        y = target[valid_idx].values
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, shuffle=False  # Don't shuffle time series
        )
        
        # Scale features
        if scale_features:
            scaler = StandardScaler()
            X_train = scaler.fit_transform(X_train)
            X_test = scaler.transform(X_test)
            self.scalers['features'] = scaler
        
        return X_train, X_test, y_train, y_test
    
    def train_linear_models(self, X_train: np.ndarray, y_train: np.ndarray, 
                          feature_names: List[str] = None) -> Dict[str, Any]:
        """Train linear regression models."""
        models = {
            'linear': LinearRegression(),
            'ridge': Ridge(alpha=1.0),
            'lasso': Lasso(alpha=0.1)
        }
        
        results = {}
        
        for name, model in models.items():
            try:
                # Train model
                model.fit(X_train, y_train)
                self.models[name] = model
                
                # Cross-validation score
                cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='r2')
                
                # Feature importance (for regularized models)
                if hasattr(model, 'coef_') and feature_names:
                    importance = pd.Series(
                        np.abs(model.coef_), 
                        index=feature_names
                    ).sort_values(ascending=False)
                    self.feature_importance[name] = importance.head(20).to_dict()
                
                results[name] = {
                    'cv_score_mean': cv_scores.mean(),
                    'cv_score_std': cv_scores.std(),
                    'n_features': X_train.shape[1],
                    'model_type': 'linear'
                }
                
            except Exception as e:
                logger.error(f"Error training {name} model: {e}")
                results[name] = {'error': str(e)}
        
        return results
    
    def train_ensemble_models(self, X_train: np.ndarray, y_train: np.ndarray,
                            feature_names: List[str] = None) -> Dict[str, Any]:
        """Train ensemble models."""
        models = {
            'random_forest': RandomForestRegressor(
                n_estimators=100, 
                max_depth=10, 
                random_state=42,
                n_jobs=-1
            )
        }
        
        results = {}
        
        for name, model in models.items():
            try:
                # Train model
                model.fit(X_train, y_train)
                self.models[name] = model
                
                # Cross-validation score
                cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='r2')
                
                # Feature importance
                if hasattr(model, 'feature_importances_') and feature_names:
                    importance = pd.Series(
                        model.feature_importances_, 
                        index=feature_names
                    ).sort_values(ascending=False)
                    self.feature_importance[name] = importance.head(20).to_dict()
                
                results[name] = {
                    'cv_score_mean': cv_scores.mean(),
                    'cv_score_std': cv_scores.std(),
                    'n_features': X_train.shape[1],
                    'model_type': 'ensemble'
                }
                
            except Exception as e:
                logger.error(f"Error training {name} model: {e}")
                results[name] = {'error': str(e)}
        
        return results
    
    def predict(self, model_name: str, X: np.ndarray) -> np.ndarray:
        """Make predictions using trained model."""
        if model_name not in self.models:
            raise ValueError(f"Model {model_name} not found")
        
        model = self.models[model_name]
        
        # Scale features if scaler exists
        if 'features' in self.scalers:
            X = self.scalers['features'].transform(X)
        
        return model.predict(X)
    
    def evaluate_model(self, model_name: str, X_test: np.ndarray, y_test: np.ndarray) -> Dict[str, float]:
        """Evaluate model performance."""
        predictions = self.predict(model_name, X_test)
        
        return {
            'mse': mean_squared_error(y_test, predictions),
            'mae': mean_absolute_error(y_test, predictions),
            'r2': r2_score(y_test, predictions),
            'rmse': np.sqrt(mean_squared_error(y_test, predictions))
        }


class AnomalyDetection:
    """Anomaly detection for market data and trading signals."""
    
    def __init__(self):
        self.detectors = {}
        self.thresholds = {}
    
    def fit_isolation_forest(self, data: pd.DataFrame, contamination: float = 0.1) -> Dict[str, Any]:
        """Fit Isolation Forest for anomaly detection."""
        try:
            # Prepare data
            X = data.fillna(method='ffill').fillna(0).values
            
            # Fit model
            detector = IsolationForest(
                contamination=contamination,
                random_state=42,
                n_jobs=-1
            )
            detector.fit(X)
            
            # Store model
            self.detectors['isolation_forest'] = detector
            
            # Calculate anomaly scores
            anomaly_scores = detector.decision_function(X)
            anomalies = detector.predict(X) == -1
            
            return {
                'model_type': 'isolation_forest',
                'contamination': contamination,
                'n_anomalies': int(anomalies.sum()),
                'anomaly_rate': float(anomalies.mean()),
                'score_threshold': float(detector.threshold_),
                'anomaly_scores': anomaly_scores.tolist()
            }
            
        except Exception as e:
            logger.error(f"Error fitting isolation forest: {e}")
            return {'error': str(e)}
    
    def detect_statistical_anomalies(self, data: pd.Series, method: str = 'zscore', 
                                   threshold: float = 3.0) -> Dict[str, Any]:
        """Detect statistical anomalies in time series."""
        try:
            if method == 'zscore':
                # Z-score method
                z_scores = np.abs((data - data.mean()) / data.std())
                anomalies = z_scores > threshold
                
            elif method == 'iqr':
                # Interquartile range method
                Q1 = data.quantile(0.25)
                Q3 = data.quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                anomalies = (data < lower_bound) | (data > upper_bound)
                
            elif method == 'modified_zscore':
                # Modified Z-score using median
                median = data.median()
                mad = np.median(np.abs(data - median))
                modified_z_scores = 0.6745 * (data - median) / mad
                anomalies = np.abs(modified_z_scores) > threshold
                
            else:
                raise ValueError(f"Unknown method: {method}")
            
            return {
                'method': method,
                'threshold': threshold,
                'n_anomalies': int(anomalies.sum()),
                'anomaly_rate': float(anomalies.mean()),
                'anomaly_indices': anomalies[anomalies].index.tolist(),
                'anomaly_values': data[anomalies].tolist()
            }
            
        except Exception as e:
            logger.error(f"Error detecting statistical anomalies: {e}")
            return {'error': str(e)}
    
    def detect_regime_changes(self, data: pd.Series, window: int = 50) -> Dict[str, Any]:
        """Detect regime changes in time series."""
        try:
            # Calculate rolling statistics
            rolling_mean = data.rolling(window).mean()
            rolling_std = data.rolling(window).std()
            
            # Detect significant changes in mean and volatility
            mean_changes = np.abs(rolling_mean.diff()) > 2 * rolling_mean.rolling(window).std()
            vol_changes = np.abs(rolling_std.diff()) > 2 * rolling_std.rolling(window).std()
            
            regime_changes = mean_changes | vol_changes
            
            return {
                'window': window,
                'n_regime_changes': int(regime_changes.sum()),
                'regime_change_rate': float(regime_changes.mean()),
                'change_points': regime_changes[regime_changes].index.tolist(),
                'rolling_mean': rolling_mean.dropna().tolist(),
                'rolling_std': rolling_std.dropna().tolist()
            }
            
        except Exception as e:
            logger.error(f"Error detecting regime changes: {e}")
            return {'error': str(e)}


class DimensionalityReduction:
    """Dimensionality reduction and clustering for market data."""
    
    def __init__(self):
        self.reducers = {}
        self.clusterers = {}
    
    def fit_pca(self, data: pd.DataFrame, n_components: Optional[int] = None, 
               variance_threshold: float = 0.95) -> Dict[str, Any]:
        """Fit PCA for dimensionality reduction."""
        try:
            # Prepare data
            X = data.fillna(method='ffill').fillna(0).values
            
            # Standardize data
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            
            # Fit PCA
            if n_components is None:
                # Determine components needed for variance threshold
                pca_temp = PCA()
                pca_temp.fit(X_scaled)
                cumsum_var = np.cumsum(pca_temp.explained_variance_ratio_)
                n_components = int(np.argmax(cumsum_var >= variance_threshold) + 1)
            
            pca = PCA(n_components=n_components)
            X_transformed = pca.fit_transform(X_scaled)
            
            # Store models
            self.reducers['pca'] = pca
            self.reducers['pca_scaler'] = scaler
            
            return {
                'n_components': n_components,
                'explained_variance_ratio': pca.explained_variance_ratio_.tolist(),
                'cumulative_variance': np.cumsum(pca.explained_variance_ratio_).tolist(),
                'total_variance_explained': float(np.sum(pca.explained_variance_ratio_)),
                'transformed_shape': X_transformed.shape,
                'original_shape': X.shape
            }
            
        except Exception as e:
            logger.error(f"Error fitting PCA: {e}")
            return {'error': str(e)}
    
    def fit_kmeans_clustering(self, data: pd.DataFrame, n_clusters: int = 5) -> Dict[str, Any]:
        """Fit K-means clustering."""
        try:
            # Prepare data
            X = data.fillna(method='ffill').fillna(0).values
            
            # Standardize data
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            
            # Fit K-means
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            cluster_labels = kmeans.fit_predict(X_scaled)
            
            # Store models
            self.clusterers['kmeans'] = kmeans
            self.clusterers['kmeans_scaler'] = scaler
            
            # Calculate cluster statistics
            cluster_stats = {}
            for i in range(n_clusters):
                cluster_mask = cluster_labels == i
                cluster_stats[f'cluster_{i}'] = {
                    'size': int(cluster_mask.sum()),
                    'percentage': float(cluster_mask.mean() * 100)
                }
            
            return {
                'n_clusters': n_clusters,
                'inertia': float(kmeans.inertia_),
                'cluster_labels': cluster_labels.tolist(),
                'cluster_centers': kmeans.cluster_centers_.tolist(),
                'cluster_statistics': cluster_stats
            }
            
        except Exception as e:
            logger.error(f"Error fitting K-means clustering: {e}")
            return {'error': str(e)}


class MLTradingEngine:
    """Main machine learning engine for trading applications."""
    
    def __init__(self):
        self.feature_engineering = FeatureEngineering()
        self.prediction_models = PredictionModels()
        self.anomaly_detection = AnomalyDetection()
        self.dimensionality_reduction = DimensionalityReduction()
    
    def full_ml_pipeline(self, price_data: pd.DataFrame, target_symbol: str, 
                        prediction_horizon: int = 5) -> Dict[str, Any]:
        """Run complete ML pipeline for trading signal generation."""
        try:
            logger.info(f"Starting ML pipeline for {target_symbol}")
            
            # 1. Feature Engineering
            technical_features = self.feature_engineering.create_technical_features(price_data)
            market_features = self.feature_engineering.create_market_regime_features(price_data)
            
            # Combine features
            all_features = pd.concat([technical_features, market_features], axis=1)
            
            # 2. Create target variable (future returns)
            target = price_data[target_symbol].pct_change(prediction_horizon).shift(-prediction_horizon)
            
            # 3. Prepare data
            X_train, X_test, y_train, y_test = self.prediction_models.prepare_data(
                all_features, target, test_size=0.2
            )
            
            # 4. Train models
            feature_names = all_features.columns.tolist()
            linear_results = self.prediction_models.train_linear_models(
                X_train, y_train, feature_names
            )
            ensemble_results = self.prediction_models.train_ensemble_models(
                X_train, y_train, feature_names
            )
            
            # 5. Evaluate models
            model_evaluations = {}
            for model_name in self.prediction_models.models.keys():
                model_evaluations[model_name] = self.prediction_models.evaluate_model(
                    model_name, X_test, y_test
                )
            
            # 6. Anomaly detection
            anomaly_results = self.anomaly_detection.fit_isolation_forest(all_features)
            
            # 7. Dimensionality reduction
            pca_results = self.dimensionality_reduction.fit_pca(all_features)
            
            return {
                'target_symbol': target_symbol,
                'prediction_horizon': prediction_horizon,
                'feature_count': len(feature_names),
                'data_points': len(all_features),
                'model_training': {**linear_results, **ensemble_results},
                'model_evaluations': model_evaluations,
                'feature_importance': self.prediction_models.feature_importance,
                'anomaly_detection': anomaly_results,
                'dimensionality_reduction': pca_results,
                'pipeline_status': 'completed'
            }
            
        except Exception as e:
            logger.error(f"Error in ML pipeline: {e}")
            return {'error': str(e), 'pipeline_status': 'failed'}


class AdvancedMLEngine(MLTradingEngine):
    """Extended ML engine with advanced features."""

    def __init__(self):
        super().__init__()
        self.feature_selectors = {}
        self.ensemble_models = {}

    def advanced_feature_selection(self, X: np.ndarray, y: np.ndarray,
                                 feature_names: List[str], method: str = 'rfe') -> Tuple[np.ndarray, List[str]]:
        """Advanced feature selection methods."""
        try:
            if method == 'rfe':
                # Recursive Feature Elimination
                estimator = RandomForestRegressor(n_estimators=50, random_state=42)
                selector = RFE(estimator, n_features_to_select=min(20, len(feature_names)))
                X_selected = selector.fit_transform(X, y)
                selected_features = [feature_names[i] for i in range(len(feature_names)) if selector.support_[i]]

            elif method == 'univariate':
                # Univariate feature selection
                selector = SelectKBest(score_func=f_regression, k=min(20, len(feature_names)))
                X_selected = selector.fit_transform(X, y)
                selected_indices = selector.get_support(indices=True)
                selected_features = [feature_names[i] for i in selected_indices]

            elif method == 'variance':
                # Variance threshold
                from sklearn.feature_selection import VarianceThreshold
                selector = VarianceThreshold(threshold=0.01)
                X_selected = selector.fit_transform(X)
                selected_indices = selector.get_support(indices=True)
                selected_features = [feature_names[i] for i in selected_indices]

            else:
                X_selected = X
                selected_features = feature_names

            self.feature_selectors[method] = selector
            logger.info(f"Feature selection ({method}): {len(feature_names)} -> {len(selected_features)} features")

            return X_selected, selected_features

        except Exception as e:
            logger.error(f"Error in feature selection: {e}")
            return X, feature_names

    def train_gradient_boosting_models(self, X_train: np.ndarray, y_train: np.ndarray,
                                     feature_names: List[str] = None) -> Dict[str, Any]:
        """Train gradient boosting models."""
        models = {
            'gradient_boosting': GradientBoostingRegressor(
                n_estimators=100,
                learning_rate=0.1,
                max_depth=6,
                random_state=42
            )
        }

        results = {}

        for name, model in models.items():
            try:
                # Train model
                model.fit(X_train, y_train)
                self.models[name] = model

                # Cross-validation score
                cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='r2')

                # Feature importance
                if hasattr(model, 'feature_importances_') and feature_names:
                    importance = pd.Series(
                        model.feature_importances_,
                        index=feature_names
                    ).sort_values(ascending=False)
                    self.feature_importance[name] = importance.head(20).to_dict()

                results[name] = {
                    'cv_score_mean': cv_scores.mean(),
                    'cv_score_std': cv_scores.std(),
                    'n_features': X_train.shape[1],
                    'model_type': 'gradient_boosting'
                }

            except Exception as e:
                logger.error(f"Error training {name} model: {e}")
                results[name] = {'error': str(e)}

        return results

    def create_ensemble_model(self, model_names: List[str], weights: List[float] = None) -> Dict[str, Any]:
        """Create ensemble from trained models."""
        try:
            if not all(name in self.models for name in model_names):
                missing = [name for name in model_names if name not in self.models]
                return {'error': f'Models not found: {missing}'}

            if weights is None:
                weights = [1.0 / len(model_names)] * len(model_names)

            # Normalize weights
            total_weight = sum(weights)
            weights = [w / total_weight for w in weights]

            ensemble_info = {
                'models': model_names,
                'weights': weights,
                'ensemble_type': 'weighted_average'
            }

            self.ensemble_models['main_ensemble'] = ensemble_info

            return {
                'ensemble_created': True,
                'models_included': model_names,
                'weights': weights
            }

        except Exception as e:
            logger.error(f"Error creating ensemble: {e}")
            return {'error': str(e)}

    def predict_ensemble(self, ensemble_name: str, X: np.ndarray) -> np.ndarray:
        """Make predictions using ensemble model."""
        if ensemble_name not in self.ensemble_models:
            raise ValueError(f"Ensemble {ensemble_name} not found")

        ensemble_info = self.ensemble_models[ensemble_name]
        model_names = ensemble_info['models']
        weights = ensemble_info['weights']

        predictions = []
        for model_name in model_names:
            pred = self.predict(model_name, X)
            predictions.append(pred)

        # Weighted average
        ensemble_pred = np.zeros_like(predictions[0])
        for i, pred in enumerate(predictions):
            ensemble_pred += weights[i] * pred

        return ensemble_pred

    def time_series_cross_validation(self, X: np.ndarray, y: np.ndarray,
                                   model_name: str, n_splits: int = 5) -> Dict[str, Any]:
        """Time series cross-validation."""
        try:
            if model_name not in self.models:
                return {'error': f'Model {model_name} not found'}

            model = self.models[model_name]
            tscv = TimeSeriesSplit(n_splits=n_splits)

            cv_scores = []
            fold_results = []

            for fold, (train_idx, test_idx) in enumerate(tscv.split(X)):
                X_train_fold, X_test_fold = X[train_idx], X[test_idx]
                y_train_fold, y_test_fold = y[train_idx], y[test_idx]

                # Train on fold
                model.fit(X_train_fold, y_train_fold)

                # Predict on test
                y_pred = model.predict(X_test_fold)

                # Calculate metrics
                mse = mean_squared_error(y_test_fold, y_pred)
                mae = mean_absolute_error(y_test_fold, y_pred)
                r2 = r2_score(y_test_fold, y_pred)

                cv_scores.append(r2)
                fold_results.append({
                    'fold': fold,
                    'mse': mse,
                    'mae': mae,
                    'r2': r2,
                    'train_size': len(train_idx),
                    'test_size': len(test_idx)
                })

            return {
                'cv_scores': cv_scores,
                'cv_mean': np.mean(cv_scores),
                'cv_std': np.std(cv_scores),
                'fold_results': fold_results,
                'n_splits': n_splits
            }

        except Exception as e:
            logger.error(f"Error in time series CV: {e}")
            return {'error': str(e)}

    def advanced_ml_pipeline(self, price_data: pd.DataFrame, target_symbol: str,
                           prediction_horizon: int = 5, use_feature_selection: bool = True,
                           create_ensemble: bool = True) -> Dict[str, Any]:
        """Advanced ML pipeline with feature selection and ensemble methods."""
        try:
            logger.info(f"Starting advanced ML pipeline for {target_symbol}")

            # 1. Feature Engineering
            technical_features = self.feature_engineering.create_technical_features(price_data)
            market_features = self.feature_engineering.create_market_regime_features(price_data)
            interaction_features = self.feature_engineering.create_interaction_features(
                pd.concat([technical_features, market_features], axis=1)
            )

            # Combine all features
            all_features = pd.concat([technical_features, market_features, interaction_features], axis=1)

            # 2. Create target variable
            target = price_data[target_symbol].pct_change(prediction_horizon).shift(-prediction_horizon)

            # 3. Prepare data
            X_train, X_test, y_train, y_test = self.prepare_data(
                all_features, target, test_size=0.2
            )

            feature_names = all_features.columns.tolist()

            # 4. Feature selection
            if use_feature_selection:
                X_train_selected, selected_features = self.advanced_feature_selection(
                    X_train, y_train, feature_names, method='rfe'
                )
                # Apply same selection to test set
                if 'rfe' in self.feature_selectors:
                    X_test_selected = self.feature_selectors['rfe'].transform(X_test)
                else:
                    X_test_selected = X_test
            else:
                X_train_selected, X_test_selected = X_train, X_test
                selected_features = feature_names

            # 5. Train models
            linear_results = self.train_linear_models(X_train_selected, y_train, selected_features)
            ensemble_results = self.train_ensemble_models(X_train_selected, y_train, selected_features)
            gb_results = self.train_gradient_boosting_models(X_train_selected, y_train, selected_features)

            # 6. Create ensemble
            ensemble_info = {}
            if create_ensemble:
                available_models = [name for name in ['linear', 'ridge', 'random_forest', 'gradient_boosting']
                                  if name in self.models]
                if len(available_models) >= 2:
                    ensemble_info = self.create_ensemble_model(available_models)

            # 7. Evaluate models
            model_evaluations = {}
            for model_name in self.models.keys():
                model_evaluations[model_name] = self.evaluate_model(
                    model_name, X_test_selected, y_test
                )

            # 8. Time series cross-validation
            ts_cv_results = {}
            for model_name in list(self.models.keys())[:3]:  # Limit to first 3 models
                ts_cv_results[model_name] = self.time_series_cross_validation(
                    X_train_selected, y_train, model_name, n_splits=3
                )

            # 9. Ensemble evaluation
            ensemble_evaluation = {}
            if 'main_ensemble' in self.ensemble_models:
                try:
                    ensemble_pred = self.predict_ensemble('main_ensemble', X_test_selected)
                    ensemble_evaluation = {
                        'mse': mean_squared_error(y_test, ensemble_pred),
                        'mae': mean_absolute_error(y_test, ensemble_pred),
                        'r2': r2_score(y_test, ensemble_pred)
                    }
                except Exception as e:
                    ensemble_evaluation = {'error': str(e)}

            return {
                'target_symbol': target_symbol,
                'prediction_horizon': prediction_horizon,
                'original_features': len(feature_names),
                'selected_features': len(selected_features),
                'data_points': len(all_features),
                'feature_selection_used': use_feature_selection,
                'model_training': {**linear_results, **ensemble_results, **gb_results},
                'model_evaluations': model_evaluations,
                'ensemble_info': ensemble_info,
                'ensemble_evaluation': ensemble_evaluation,
                'time_series_cv': ts_cv_results,
                'feature_importance': self.feature_importance,
                'pipeline_status': 'completed'
            }

        except Exception as e:
            logger.error(f"Error in advanced ML pipeline: {e}")
            return {'error': str(e), 'pipeline_status': 'failed'}


# Global instances
ml_engine = MLTradingEngine()
advanced_ml_engine = AdvancedMLEngine()
