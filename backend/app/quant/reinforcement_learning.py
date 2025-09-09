"""
Reinforcement Learning Trading Agent with Q-Learning and Deep Q-Network (DQN).
Advanced RL environment for autonomous trading strategy development.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass
from collections import deque
import random
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


@dataclass
class TradingState:
    """Trading environment state representation."""
    prices: np.ndarray
    positions: np.ndarray
    cash: float
    portfolio_value: float
    returns: np.ndarray
    technical_indicators: np.ndarray
    market_features: np.ndarray
    time_step: int


@dataclass
class RLConfig:
    """Configuration for reinforcement learning agent."""
    # Environment parameters
    initial_capital: float = 100000.0
    transaction_cost: float = 0.001
    max_position: float = 1.0
    lookback_window: int = 20
    
    # RL parameters
    learning_rate: float = 0.001
    discount_factor: float = 0.95
    epsilon_start: float = 1.0
    epsilon_end: float = 0.01
    epsilon_decay: float = 0.995
    memory_size: int = 10000
    batch_size: int = 32
    target_update_freq: int = 100
    
    # Reward parameters
    return_reward_weight: float = 1.0
    risk_penalty_weight: float = 0.1
    transaction_penalty_weight: float = 0.05


class TradingEnvironment:
    """Trading environment for reinforcement learning."""
    
    def __init__(self, price_data: pd.DataFrame, config: RLConfig = None):
        self.price_data = price_data
        self.config = config or RLConfig()
        self.symbols = list(price_data.columns)
        self.n_assets = len(self.symbols)
        
        # State space dimensions
        self.price_features = self.config.lookback_window * self.n_assets
        self.technical_features = 10 * self.n_assets  # Technical indicators per asset
        self.portfolio_features = self.n_assets + 2  # Positions + cash + portfolio_value
        self.state_dim = self.price_features + self.technical_features + self.portfolio_features
        
        # Action space: [hold, buy, sell] for each asset
        self.action_dim = 3 ** self.n_assets
        
        self.reset()
        
    def reset(self) -> np.ndarray:
        """Reset environment to initial state."""
        self.current_step = self.config.lookback_window
        self.cash = self.config.initial_capital
        self.positions = np.zeros(self.n_assets)
        self.portfolio_value = self.config.initial_capital
        self.total_reward = 0.0
        self.trade_count = 0
        
        return self._get_state()
    
    def _get_state(self) -> np.ndarray:
        """Get current environment state."""
        if self.current_step >= len(self.price_data):
            return np.zeros(self.state_dim)
        
        # Price features (lookback window)
        start_idx = max(0, self.current_step - self.config.lookback_window)
        price_window = self.price_data.iloc[start_idx:self.current_step].values.flatten()
        
        # Pad if necessary
        if len(price_window) < self.price_features:
            padding = np.zeros(self.price_features - len(price_window))
            price_window = np.concatenate([padding, price_window])
        
        # Technical indicators
        technical_features = self._calculate_technical_features()
        
        # Portfolio features
        current_prices = self.price_data.iloc[self.current_step].values
        portfolio_features = np.concatenate([
            self.positions,
            [self.cash / self.config.initial_capital],  # Normalized cash
            [self.portfolio_value / self.config.initial_capital]  # Normalized portfolio value
        ])
        
        # Combine all features
        state = np.concatenate([price_window, technical_features, portfolio_features])
        return state.astype(np.float32)
    
    def _calculate_technical_features(self) -> np.ndarray:
        """Calculate technical indicators for current state."""
        features = []
        
        for i, symbol in enumerate(self.symbols):
            prices = self.price_data[symbol].iloc[:self.current_step]
            
            if len(prices) < 20:
                # Not enough data, return zeros
                features.extend([0.0] * 10)
                continue
            
            # Moving averages
            sma_5 = prices.rolling(5).mean().iloc[-1] if len(prices) >= 5 else prices.iloc[-1]
            sma_20 = prices.rolling(20).mean().iloc[-1]
            
            # RSI
            delta = prices.diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            rsi_value = rsi.iloc[-1] if not np.isnan(rsi.iloc[-1]) else 50.0
            
            # Volatility
            volatility = prices.pct_change().rolling(20).std().iloc[-1]
            volatility = volatility if not np.isnan(volatility) else 0.02
            
            # Price ratios
            price_to_sma5 = prices.iloc[-1] / sma_5 if sma_5 > 0 else 1.0
            price_to_sma20 = prices.iloc[-1] / sma_20 if sma_20 > 0 else 1.0
            
            # Momentum
            momentum_5 = (prices.iloc[-1] / prices.iloc[-6] - 1) if len(prices) >= 6 else 0.0
            momentum_20 = (prices.iloc[-1] / prices.iloc[-21] - 1) if len(prices) >= 21 else 0.0
            
            # Bollinger Bands position
            bb_middle = sma_20
            bb_std = prices.rolling(20).std().iloc[-1]
            bb_position = (prices.iloc[-1] - bb_middle) / (2 * bb_std) if bb_std > 0 else 0.0
            
            # Volume proxy (using price volatility)
            volume_proxy = volatility * 100
            
            features.extend([
                price_to_sma5 - 1.0,  # Normalized
                price_to_sma20 - 1.0,  # Normalized
                (rsi_value - 50) / 50,  # Normalized RSI
                volatility * 100,  # Scaled volatility
                momentum_5,
                momentum_20,
                bb_position,
                volume_proxy,
                np.tanh(gain.iloc[-1] * 100) if not np.isnan(gain.iloc[-1]) else 0.0,
                np.tanh(loss.iloc[-1] * 100) if not np.isnan(loss.iloc[-1]) else 0.0
            ])
        
        return np.array(features, dtype=np.float32)
    
    def step(self, action: int) -> Tuple[np.ndarray, float, bool, Dict]:
        """Execute action and return next state, reward, done, info."""
        if self.current_step >= len(self.price_data) - 1:
            return self._get_state(), 0.0, True, {}
        
        # Decode action
        actions = self._decode_action(action)
        
        # Get current and next prices
        current_prices = self.price_data.iloc[self.current_step].values
        next_prices = self.price_data.iloc[self.current_step + 1].values
        
        # Calculate portfolio value before action
        portfolio_value_before = self.cash + np.sum(self.positions * current_prices)
        
        # Execute trades
        transaction_cost = 0.0
        for i, act in enumerate(actions):
            if act == 1:  # Buy
                max_shares = self.cash / (current_prices[i] * (1 + self.config.transaction_cost))
                shares_to_buy = min(max_shares, self.config.max_position - self.positions[i])
                if shares_to_buy > 0:
                    cost = shares_to_buy * current_prices[i] * (1 + self.config.transaction_cost)
                    self.cash -= cost
                    self.positions[i] += shares_to_buy
                    transaction_cost += shares_to_buy * current_prices[i] * self.config.transaction_cost
                    self.trade_count += 1
            elif act == 2:  # Sell
                shares_to_sell = min(self.positions[i], self.config.max_position)
                if shares_to_sell > 0:
                    proceeds = shares_to_sell * current_prices[i] * (1 - self.config.transaction_cost)
                    self.cash += proceeds
                    self.positions[i] -= shares_to_sell
                    transaction_cost += shares_to_sell * current_prices[i] * self.config.transaction_cost
                    self.trade_count += 1
        
        # Move to next time step
        self.current_step += 1
        
        # Calculate portfolio value after action
        portfolio_value_after = self.cash + np.sum(self.positions * next_prices)
        
        # Calculate reward
        reward = self._calculate_reward(portfolio_value_before, portfolio_value_after, transaction_cost)
        self.total_reward += reward
        self.portfolio_value = portfolio_value_after
        
        # Check if done
        done = self.current_step >= len(self.price_data) - 1 or portfolio_value_after <= 0
        
        # Info
        info = {
            'portfolio_value': portfolio_value_after,
            'cash': self.cash,
            'positions': self.positions.copy(),
            'transaction_cost': transaction_cost,
            'trade_count': self.trade_count
        }
        
        return self._get_state(), reward, done, info
    
    def _decode_action(self, action: int) -> List[int]:
        """Decode integer action to list of actions for each asset."""
        actions = []
        for i in range(self.n_assets):
            actions.append(action % 3)
            action //= 3
        return actions
    
    def _calculate_reward(self, portfolio_before: float, portfolio_after: float, transaction_cost: float) -> float:
        """Calculate reward for the action taken."""
        # Return-based reward
        portfolio_return = (portfolio_after - portfolio_before) / portfolio_before
        return_reward = portfolio_return * self.config.return_reward_weight
        
        # Risk penalty (volatility of recent returns)
        if hasattr(self, 'recent_returns'):
            self.recent_returns.append(portfolio_return)
        else:
            self.recent_returns = deque([portfolio_return], maxlen=20)
        
        if len(self.recent_returns) > 1:
            risk_penalty = np.std(self.recent_returns) * self.config.risk_penalty_weight
        else:
            risk_penalty = 0.0
        
        # Transaction cost penalty
        transaction_penalty = (transaction_cost / self.config.initial_capital) * self.config.transaction_penalty_weight
        
        # Total reward
        total_reward = return_reward - risk_penalty - transaction_penalty
        
        return total_reward


class QLearningAgent:
    """Q-Learning agent for trading."""
    
    def __init__(self, state_dim: int, action_dim: int, config: RLConfig = None):
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.config = config or RLConfig()
        
        # Q-table (simplified for demonstration)
        self.q_table = {}
        self.epsilon = self.config.epsilon_start
        
        # Experience replay
        self.memory = deque(maxlen=self.config.memory_size)
        
    def _state_to_key(self, state: np.ndarray) -> str:
        """Convert state to string key for Q-table."""
        # Discretize continuous state for Q-table
        discretized = np.round(state * 10).astype(int)
        return str(discretized.tolist())
    
    def get_action(self, state: np.ndarray, training: bool = True) -> int:
        """Get action using epsilon-greedy policy."""
        if training and random.random() < self.epsilon:
            return random.randint(0, self.action_dim - 1)
        
        state_key = self._state_to_key(state)
        if state_key not in self.q_table:
            self.q_table[state_key] = np.zeros(self.action_dim)
        
        return np.argmax(self.q_table[state_key])
    
    def update(self, state: np.ndarray, action: int, reward: float, 
               next_state: np.ndarray, done: bool):
        """Update Q-values."""
        state_key = self._state_to_key(state)
        next_state_key = self._state_to_key(next_state)
        
        if state_key not in self.q_table:
            self.q_table[state_key] = np.zeros(self.action_dim)
        if next_state_key not in self.q_table:
            self.q_table[next_state_key] = np.zeros(self.action_dim)
        
        # Q-learning update
        if done:
            target = reward
        else:
            target = reward + self.config.discount_factor * np.max(self.q_table[next_state_key])
        
        self.q_table[state_key][action] += self.config.learning_rate * (
            target - self.q_table[state_key][action]
        )
        
        # Decay epsilon
        self.epsilon = max(self.config.epsilon_end, self.epsilon * self.config.epsilon_decay)
    
    def save_experience(self, state: np.ndarray, action: int, reward: float,
                       next_state: np.ndarray, done: bool):
        """Save experience to replay buffer."""
        self.memory.append((state, action, reward, next_state, done))


class RLTradingEngine:
    """Main reinforcement learning trading engine."""
    
    def __init__(self, config: RLConfig = None):
        self.config = config or RLConfig()
        self.agent = None
        self.environment = None
        self.training_history = []
        
    def setup_environment(self, price_data: pd.DataFrame):
        """Setup trading environment with price data."""
        self.environment = TradingEnvironment(price_data, self.config)
        self.agent = QLearningAgent(
            self.environment.state_dim,
            self.environment.action_dim,
            self.config
        )
        logger.info(f"RL environment setup: {len(price_data)} time steps, {self.environment.n_assets} assets")
    
    def train(self, episodes: int = 1000) -> Dict[str, Any]:
        """Train the RL agent."""
        if not self.environment or not self.agent:
            raise ValueError("Environment not setup. Call setup_environment first.")
        
        episode_rewards = []
        episode_portfolio_values = []
        
        logger.info(f"Starting RL training for {episodes} episodes")
        
        for episode in range(episodes):
            state = self.environment.reset()
            total_reward = 0.0
            steps = 0
            
            while True:
                # Get action
                action = self.agent.get_action(state, training=True)
                
                # Take step
                next_state, reward, done, info = self.environment.step(action)
                
                # Update agent
                self.agent.update(state, action, reward, next_state, done)
                
                # Save experience
                self.agent.save_experience(state, action, reward, next_state, done)
                
                total_reward += reward
                steps += 1
                state = next_state
                
                if done:
                    break
            
            episode_rewards.append(total_reward)
            episode_portfolio_values.append(info['portfolio_value'])
            
            # Log progress
            if episode % 100 == 0:
                avg_reward = np.mean(episode_rewards[-100:])
                avg_portfolio = np.mean(episode_portfolio_values[-100:])
                logger.info(f"Episode {episode}: Avg Reward = {avg_reward:.4f}, "
                          f"Avg Portfolio = ${avg_portfolio:,.2f}, Epsilon = {self.agent.epsilon:.3f}")
        
        # Training results
        results = {
            'episodes': episodes,
            'final_epsilon': self.agent.epsilon,
            'episode_rewards': episode_rewards,
            'episode_portfolio_values': episode_portfolio_values,
            'avg_final_reward': np.mean(episode_rewards[-100:]),
            'avg_final_portfolio': np.mean(episode_portfolio_values[-100:]),
            'q_table_size': len(self.agent.q_table),
            'training_completed': True
        }
        
        self.training_history.append(results)
        logger.info(f"RL training completed. Final avg reward: {results['avg_final_reward']:.4f}")
        
        return results
    
    def evaluate(self, test_data: pd.DataFrame) -> Dict[str, Any]:
        """Evaluate trained agent on test data."""
        if not self.agent:
            raise ValueError("Agent not trained. Call train first.")
        
        # Setup test environment
        test_env = TradingEnvironment(test_data, self.config)
        
        state = test_env.reset()
        total_reward = 0.0
        portfolio_values = [test_env.portfolio_value]
        actions_taken = []
        
        while True:
            # Get action (no exploration)
            action = self.agent.get_action(state, training=False)
            actions_taken.append(action)
            
            # Take step
            next_state, reward, done, info = test_env.step(action)
            
            total_reward += reward
            portfolio_values.append(info['portfolio_value'])
            state = next_state
            
            if done:
                break
        
        # Calculate performance metrics
        returns = np.diff(portfolio_values) / portfolio_values[:-1]
        
        results = {
            'total_reward': total_reward,
            'final_portfolio_value': portfolio_values[-1],
            'total_return': (portfolio_values[-1] - self.config.initial_capital) / self.config.initial_capital,
            'sharpe_ratio': np.mean(returns) / np.std(returns) * np.sqrt(252) if np.std(returns) > 0 else 0,
            'max_drawdown': self._calculate_max_drawdown(portfolio_values),
            'portfolio_values': portfolio_values,
            'actions_taken': actions_taken,
            'trade_count': test_env.trade_count,
            'evaluation_completed': True
        }
        
        return results
    
    def _calculate_max_drawdown(self, portfolio_values: List[float]) -> float:
        """Calculate maximum drawdown."""
        peak = portfolio_values[0]
        max_dd = 0.0
        
        for value in portfolio_values:
            if value > peak:
                peak = value
            drawdown = (peak - value) / peak
            max_dd = max(max_dd, drawdown)
        
        return max_dd


# Global instance
rl_engine = RLTradingEngine()
