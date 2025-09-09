"""
Advanced Market Sentiment Analysis and Alternative Data Processing.
Includes news sentiment, social media analysis, and market psychology indicators.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


class TextSentimentAnalyzer:
    """Text-based sentiment analysis for financial news and social media."""
    
    def __init__(self):
        # Financial sentiment lexicon (simplified)
        self.positive_words = {
            'bullish', 'rally', 'surge', 'gain', 'profit', 'growth', 'strong', 'positive',
            'outperform', 'beat', 'exceed', 'upgrade', 'buy', 'recommend', 'optimistic',
            'confident', 'momentum', 'breakout', 'uptrend', 'recovery', 'expansion'
        }
        
        self.negative_words = {
            'bearish', 'crash', 'plunge', 'loss', 'decline', 'weak', 'negative',
            'underperform', 'miss', 'downgrade', 'sell', 'pessimistic', 'concern',
            'risk', 'volatility', 'breakdown', 'downtrend', 'recession', 'correction'
        }
        
        # Financial intensifiers
        self.intensifiers = {
            'very': 1.5, 'extremely': 2.0, 'highly': 1.8, 'significantly': 1.7,
            'substantially': 1.6, 'dramatically': 2.0, 'sharply': 1.8, 'strongly': 1.7
        }
        
        # Negation words
        self.negations = {'not', 'no', 'never', 'none', 'neither', 'nor', 'nothing'}
        
    def preprocess_text(self, text: str) -> List[str]:
        """Preprocess text for sentiment analysis."""
        # Convert to lowercase and remove special characters
        text = re.sub(r'[^a-zA-Z\s]', '', text.lower())
        
        # Split into words
        words = text.split()
        
        # Remove common stop words (simplified)
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        words = [word for word in words if word not in stop_words]
        
        return words
    
    def calculate_sentiment_score(self, text: str) -> Dict[str, float]:
        """Calculate sentiment score for text."""
        words = self.preprocess_text(text)
        
        positive_score = 0.0
        negative_score = 0.0
        total_words = len(words)
        
        i = 0
        while i < len(words):
            word = words[i]
            
            # Check for intensifiers
            intensifier = 1.0
            if i > 0 and words[i-1] in self.intensifiers:
                intensifier = self.intensifiers[words[i-1]]
            
            # Check for negations
            negated = False
            if i > 0 and words[i-1] in self.negations:
                negated = True
            elif i > 1 and words[i-2] in self.negations:
                negated = True
            
            # Calculate sentiment
            if word in self.positive_words:
                score = 1.0 * intensifier
                if negated:
                    negative_score += score
                else:
                    positive_score += score
            elif word in self.negative_words:
                score = 1.0 * intensifier
                if negated:
                    positive_score += score
                else:
                    negative_score += score
            
            i += 1
        
        # Normalize scores
        if total_words > 0:
            positive_score /= total_words
            negative_score /= total_words
        
        # Calculate compound score
        compound_score = positive_score - negative_score
        
        return {
            'positive': positive_score,
            'negative': negative_score,
            'neutral': max(0, 1 - positive_score - negative_score),
            'compound': compound_score
        }
    
    def analyze_news_batch(self, news_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Analyze sentiment for batch of news articles."""
        results = []
        
        for article in news_data:
            title = article.get('title', '')
            content = article.get('content', '')
            timestamp = article.get('timestamp', datetime.now())
            symbol = article.get('symbol', 'UNKNOWN')
            
            # Analyze title and content
            title_sentiment = self.calculate_sentiment_score(title)
            content_sentiment = self.calculate_sentiment_score(content)
            
            # Weighted average (title has more weight)
            combined_sentiment = {
                'positive': 0.6 * title_sentiment['positive'] + 0.4 * content_sentiment['positive'],
                'negative': 0.6 * title_sentiment['negative'] + 0.4 * content_sentiment['negative'],
                'neutral': 0.6 * title_sentiment['neutral'] + 0.4 * content_sentiment['neutral'],
                'compound': 0.6 * title_sentiment['compound'] + 0.4 * content_sentiment['compound']
            }
            
            results.append({
                'timestamp': timestamp,
                'symbol': symbol,
                'title': title,
                'sentiment_positive': combined_sentiment['positive'],
                'sentiment_negative': combined_sentiment['negative'],
                'sentiment_neutral': combined_sentiment['neutral'],
                'sentiment_compound': combined_sentiment['compound']
            })
        
        return pd.DataFrame(results)


class MarketPsychologyIndicators:
    """Market psychology and behavioral finance indicators."""
    
    @staticmethod
    def fear_greed_index(price_data: pd.DataFrame, volume_proxy: pd.DataFrame = None) -> pd.Series:
        """Calculate Fear & Greed Index based on multiple factors."""
        # Price momentum (25% weight)
        returns = price_data.pct_change()
        momentum_score = returns.rolling(20).mean().mean(axis=1)
        momentum_normalized = (momentum_score - momentum_score.rolling(252).mean()) / momentum_score.rolling(252).std()
        
        # Volatility (25% weight) - inverted (high vol = fear)
        volatility = returns.rolling(20).std().mean(axis=1)
        vol_normalized = -(volatility - volatility.rolling(252).mean()) / volatility.rolling(252).std()
        
        # Market breadth (25% weight)
        positive_returns = (returns > 0).sum(axis=1) / len(price_data.columns)
        breadth_normalized = (positive_returns - 0.5) * 2  # Scale to -1 to 1
        
        # Price strength (25% weight)
        price_strength = (price_data / price_data.rolling(50).mean()).mean(axis=1) - 1
        strength_normalized = (price_strength - price_strength.rolling(252).mean()) / price_strength.rolling(252).std()
        
        # Combine indicators
        fear_greed = (momentum_normalized + vol_normalized + breadth_normalized + strength_normalized) / 4
        
        # Scale to 0-100 (0 = extreme fear, 100 = extreme greed)
        fear_greed_scaled = 50 + 25 * np.tanh(fear_greed)
        
        return fear_greed_scaled.fillna(50)
    
    @staticmethod
    def vix_proxy(price_data: pd.DataFrame, window: int = 20) -> pd.Series:
        """Calculate VIX-like volatility index."""
        returns = price_data.pct_change()
        
        # Realized volatility
        realized_vol = returns.rolling(window).std().mean(axis=1) * np.sqrt(252) * 100
        
        # Implied volatility proxy using option-like calculation
        # Using Black-Scholes-like approach with price movements
        price_ratios = price_data / price_data.shift(1)
        log_returns = np.log(price_ratios)
        
        # Calculate implied volatility proxy
        implied_vol_proxy = log_returns.rolling(window).std().mean(axis=1) * np.sqrt(252) * 100
        
        # Combine realized and implied
        vix_proxy = 0.7 * implied_vol_proxy + 0.3 * realized_vol
        
        return vix_proxy.fillna(20)
    
    @staticmethod
    def put_call_ratio_proxy(price_data: pd.DataFrame) -> pd.Series:
        """Calculate Put/Call ratio proxy using price action."""
        returns = price_data.pct_change()
        
        # Proxy: ratio of negative to positive return days
        negative_days = (returns < 0).sum(axis=1)
        positive_days = (returns > 0).sum(axis=1)
        
        # Avoid division by zero
        put_call_proxy = negative_days / (positive_days + 1e-6)
        
        # Smooth the ratio
        put_call_smooth = put_call_proxy.rolling(10).mean()
        
        return put_call_smooth.fillna(1.0)
    
    @staticmethod
    def insider_sentiment_proxy(price_data: pd.DataFrame, volume_proxy: pd.DataFrame = None) -> pd.Series:
        """Proxy for insider sentiment using price and volume patterns."""
        returns = price_data.pct_change()
        
        # Look for unusual price movements
        price_momentum = returns.rolling(5).mean().mean(axis=1)
        price_acceleration = price_momentum.diff()
        
        # Volume confirmation (if available)
        if volume_proxy is not None:
            volume_change = volume_proxy.pct_change().mean(axis=1)
            insider_proxy = price_acceleration * (1 + volume_change)
        else:
            insider_proxy = price_acceleration
        
        # Normalize
        insider_normalized = (insider_proxy - insider_proxy.rolling(252).mean()) / insider_proxy.rolling(252).std()
        
        return insider_normalized.fillna(0)


class AlternativeDataProcessor:
    """Process alternative data sources for trading signals."""
    
    def __init__(self):
        self.sentiment_analyzer = TextSentimentAnalyzer()
        self.psychology_indicators = MarketPsychologyIndicators()
        
    def process_social_media_data(self, social_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Process social media sentiment data."""
        # Convert to news-like format for sentiment analysis
        processed_data = []
        
        for post in social_data:
            processed_data.append({
                'title': post.get('text', ''),
                'content': '',
                'timestamp': post.get('timestamp', datetime.now()),
                'symbol': post.get('symbol', 'MARKET'),
                'platform': post.get('platform', 'unknown'),
                'engagement': post.get('likes', 0) + post.get('shares', 0) + post.get('comments', 0)
            })
        
        # Analyze sentiment
        sentiment_df = self.sentiment_analyzer.analyze_news_batch(processed_data)
        
        # Add engagement weighting
        if 'engagement' in sentiment_df.columns:
            sentiment_df['weighted_sentiment'] = (
                sentiment_df['sentiment_compound'] * 
                np.log1p(sentiment_df['engagement'])
            )
        
        return sentiment_df
    
    def create_sentiment_signals(self, sentiment_data: pd.DataFrame, 
                                price_data: pd.DataFrame) -> pd.DataFrame:
        """Create trading signals from sentiment data."""
        # Aggregate sentiment by symbol and time
        sentiment_agg = sentiment_data.groupby(['symbol', 'timestamp']).agg({
            'sentiment_compound': 'mean',
            'sentiment_positive': 'mean',
            'sentiment_negative': 'mean'
        }).reset_index()
        
        # Create time-based features
        sentiment_agg['hour'] = pd.to_datetime(sentiment_agg['timestamp']).dt.hour
        sentiment_agg['day_of_week'] = pd.to_datetime(sentiment_agg['timestamp']).dt.dayofweek
        
        # Calculate sentiment momentum
        sentiment_agg = sentiment_agg.sort_values(['symbol', 'timestamp'])
        sentiment_agg['sentiment_momentum'] = sentiment_agg.groupby('symbol')['sentiment_compound'].diff()
        
        # Generate signals
        sentiment_agg['sentiment_signal'] = 0
        sentiment_agg.loc[sentiment_agg['sentiment_compound'] > 0.1, 'sentiment_signal'] = 1  # Bullish
        sentiment_agg.loc[sentiment_agg['sentiment_compound'] < -0.1, 'sentiment_signal'] = -1  # Bearish
        
        # Strong sentiment signals
        sentiment_agg['strong_sentiment_signal'] = 0
        sentiment_agg.loc[sentiment_agg['sentiment_compound'] > 0.2, 'strong_sentiment_signal'] = 1
        sentiment_agg.loc[sentiment_agg['sentiment_compound'] < -0.2, 'strong_sentiment_signal'] = -1
        
        return sentiment_agg
    
    def calculate_market_psychology_dashboard(self, price_data: pd.DataFrame, 
                                            volume_data: pd.DataFrame = None) -> Dict[str, pd.Series]:
        """Calculate comprehensive market psychology dashboard."""
        dashboard = {}
        
        # Fear & Greed Index
        dashboard['fear_greed_index'] = self.psychology_indicators.fear_greed_index(price_data, volume_data)
        
        # VIX Proxy
        dashboard['volatility_index'] = self.psychology_indicators.vix_proxy(price_data)
        
        # Put/Call Ratio Proxy
        dashboard['put_call_ratio'] = self.psychology_indicators.put_call_ratio_proxy(price_data)
        
        # Insider Sentiment Proxy
        dashboard['insider_sentiment'] = self.psychology_indicators.insider_sentiment_proxy(price_data, volume_data)
        
        # Market breadth
        returns = price_data.pct_change()
        dashboard['market_breadth'] = (returns > 0).sum(axis=1) / len(price_data.columns)
        
        # Momentum indicators
        dashboard['price_momentum'] = returns.rolling(20).mean().mean(axis=1)
        dashboard['momentum_acceleration'] = dashboard['price_momentum'].diff()
        
        return dashboard
    
    def generate_alternative_data_signals(self, price_data: pd.DataFrame,
                                        sentiment_data: pd.DataFrame = None,
                                        volume_data: pd.DataFrame = None) -> Dict[str, Any]:
        """Generate comprehensive alternative data trading signals."""
        try:
            signals = {}
            
            # Market psychology dashboard
            psychology_dashboard = self.calculate_market_psychology_dashboard(price_data, volume_data)
            signals['psychology_indicators'] = psychology_dashboard
            
            # Sentiment signals (if available)
            if sentiment_data is not None and not sentiment_data.empty:
                sentiment_signals = self.create_sentiment_signals(sentiment_data, price_data)
                signals['sentiment_signals'] = sentiment_signals
            
            # Combined signal generation
            combined_signals = pd.DataFrame(index=price_data.index)
            
            # Fear & Greed based signals
            fg_index = psychology_dashboard['fear_greed_index']
            combined_signals['fear_greed_signal'] = 0
            combined_signals.loc[fg_index < 20, 'fear_greed_signal'] = 1  # Extreme fear = buy
            combined_signals.loc[fg_index > 80, 'fear_greed_signal'] = -1  # Extreme greed = sell
            
            # Volatility based signals
            vol_index = psychology_dashboard['volatility_index']
            vol_threshold = vol_index.rolling(252).quantile(0.8)
            combined_signals['volatility_signal'] = 0
            combined_signals.loc[vol_index > vol_threshold, 'volatility_signal'] = -1  # High vol = caution
            
            # Momentum based signals
            momentum = psychology_dashboard['price_momentum']
            combined_signals['momentum_signal'] = 0
            combined_signals.loc[momentum > momentum.rolling(50).quantile(0.7), 'momentum_signal'] = 1
            combined_signals.loc[momentum < momentum.rolling(50).quantile(0.3), 'momentum_signal'] = -1
            
            # Composite signal
            signal_columns = ['fear_greed_signal', 'volatility_signal', 'momentum_signal']
            combined_signals['composite_signal'] = combined_signals[signal_columns].mean(axis=1)
            
            signals['combined_signals'] = combined_signals
            
            # Signal strength and confidence
            signals['signal_strength'] = {
                'fear_greed_strength': np.abs(fg_index - 50) / 50,
                'volatility_strength': (vol_index - vol_index.rolling(252).mean()) / vol_index.rolling(252).std(),
                'momentum_strength': np.abs(momentum) / momentum.rolling(252).std()
            }
            
            return {
                'signals': signals,
                'signal_count': len(combined_signals),
                'latest_signals': combined_signals.iloc[-1].to_dict() if not combined_signals.empty else {},
                'processing_status': 'completed'
            }
            
        except Exception as e:
            logger.error(f"Error generating alternative data signals: {e}")
            return {'error': str(e), 'processing_status': 'failed'}


# Sample data generators for testing
class SampleDataGenerator:
    """Generate sample alternative data for testing."""
    
    @staticmethod
    def generate_sample_news_data(symbols: List[str], days: int = 30) -> List[Dict[str, Any]]:
        """Generate sample news data."""
        news_data = []
        
        positive_headlines = [
            "{} reports strong quarterly earnings",
            "{} announces major partnership deal",
            "{} stock upgraded by analysts",
            "{} shows bullish momentum in trading",
            "{} beats market expectations"
        ]
        
        negative_headlines = [
            "{} faces regulatory concerns",
            "{} reports disappointing results",
            "{} stock downgraded by analysts",
            "{} shows bearish trend",
            "{} misses earnings expectations"
        ]
        
        for day in range(days):
            date = datetime.now() - timedelta(days=day)
            
            for symbol in symbols:
                # Random number of articles per day per symbol
                num_articles = np.random.poisson(2)
                
                for _ in range(num_articles):
                    sentiment_type = np.random.choice(['positive', 'negative', 'neutral'], p=[0.4, 0.3, 0.3])
                    
                    if sentiment_type == 'positive':
                        title = np.random.choice(positive_headlines).format(symbol)
                    elif sentiment_type == 'negative':
                        title = np.random.choice(negative_headlines).format(symbol)
                    else:
                        title = f"{symbol} trading update and market analysis"
                    
                    news_data.append({
                        'title': title,
                        'content': f"Market analysis and trading information for {symbol}",
                        'timestamp': date,
                        'symbol': symbol
                    })
        
        return news_data
    
    @staticmethod
    def generate_sample_social_data(symbols: List[str], days: int = 7) -> List[Dict[str, Any]]:
        """Generate sample social media data."""
        social_data = []
        
        positive_posts = [
            "{} to the moon! 🚀",
            "Bullish on {} right now",
            "{} looking strong today",
            "Great news for {} holders",
            "{} breakout incoming"
        ]
        
        negative_posts = [
            "{} looking weak today",
            "Bearish on {} for now",
            "{} might see correction",
            "Concerned about {} trend",
            "{} facing headwinds"
        ]
        
        for day in range(days):
            date = datetime.now() - timedelta(days=day)
            
            for symbol in symbols:
                # Random number of posts per day
                num_posts = np.random.poisson(10)
                
                for _ in range(num_posts):
                    sentiment_type = np.random.choice(['positive', 'negative', 'neutral'], p=[0.45, 0.25, 0.3])
                    
                    if sentiment_type == 'positive':
                        text = np.random.choice(positive_posts).format(symbol)
                    elif sentiment_type == 'negative':
                        text = np.random.choice(negative_posts).format(symbol)
                    else:
                        text = f"What do you think about {symbol}?"
                    
                    social_data.append({
                        'text': text,
                        'timestamp': date,
                        'symbol': symbol,
                        'platform': np.random.choice(['twitter', 'reddit', 'telegram']),
                        'likes': np.random.poisson(50),
                        'shares': np.random.poisson(10),
                        'comments': np.random.poisson(20)
                    })
        
        return social_data


# Global instance
sentiment_engine = AlternativeDataProcessor()
