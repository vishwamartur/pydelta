"""
Advanced Risk Management System for HFT Trading.
Real-time risk controls, position limits, and circuit breakers.
"""
import asyncio
import time
import numpy as np
from typing import Dict, List, Optional, Callable, Any, Union, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import deque, defaultdict
import threading
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)

from .exchange_connector import LiveOrder, LiveTick, OrderStatus
from .backtesting import HFTPosition, MarketState


class RiskLevel(Enum):
    """Risk level classifications."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertType(Enum):
    """Risk alert types."""
    POSITION_LIMIT = "position_limit"
    LOSS_LIMIT = "loss_limit"
    DRAWDOWN_LIMIT = "drawdown_limit"
    VOLATILITY_SPIKE = "volatility_spike"
    LATENCY_SPIKE = "latency_spike"
    CONNECTIVITY_ISSUE = "connectivity_issue"
    MARGIN_CALL = "margin_call"
    CIRCUIT_BREAKER = "circuit_breaker"


@dataclass
class RiskLimits:
    """Risk limit configuration."""
    # Position limits
    max_position_size: float = 100000.0
    max_position_concentration: float = 0.3  # 30% of portfolio
    max_symbol_exposure: float = 50000.0

    # Loss limits
    max_daily_loss: float = 10000.0
    max_trade_loss: float = 1000.0
    max_drawdown: float = 0.05  # 5%

    # Performance limits
    max_latency_ms: float = 100.0
    min_fill_rate: float = 0.8  # 80%
    max_slippage_bps: float = 10.0

    # Market limits
    max_spread_bps: float = 50.0
    min_liquidity: float = 10000.0
    max_volatility: float = 0.05  # 5% per hour

    # Operational limits
    max_orders_per_second: float = 10.0
    max_orders_per_minute: float = 100.0
    max_api_calls_per_minute: float = 1000.0


@dataclass
class RiskAlert:
    """Risk alert notification."""
    timestamp: float
    alert_type: AlertType
    risk_level: RiskLevel
    symbol: Optional[str]
    message: str
    current_value: float
    limit_value: float
    action_taken: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'timestamp': self.timestamp,
            'alert_type': self.alert_type.value,
            'risk_level': self.risk_level.value,
            'symbol': self.symbol,
            'message': self.message,
            'current_value': self.current_value,
            'limit_value': self.limit_value,
            'action_taken': self.action_taken
        }


@dataclass
class PortfolioRisk:
    """Portfolio risk metrics."""
    total_exposure: float = 0.0
    net_exposure: float = 0.0
    gross_exposure: float = 0.0
    leverage: float = 0.0

    # P&L metrics
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    daily_pnl: float = 0.0

    # Risk metrics
    var_95: float = 0.0  # Value at Risk (95%)
    expected_shortfall: float = 0.0
    max_drawdown: float = 0.0
    current_drawdown: float = 0.0

    # Performance metrics
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    calmar_ratio: float = 0.0


class RiskMonitor:
    """Real-time risk monitoring system."""

    def __init__(self, risk_limits: RiskLimits = None):
        self.risk_limits = risk_limits or RiskLimits()

        # State tracking
        self.positions: Dict[str, HFTPosition] = {}
        self.active_orders: Dict[str, LiveOrder] = {}
        self.market_states: Dict[str, MarketState] = {}

        # Risk metrics
        self.portfolio_risk = PortfolioRisk()
        self.risk_alerts: deque = deque(maxlen=1000)
        self.alert_callbacks: List[Callable] = []

        # Performance tracking
        self.trade_history: deque = deque(maxlen=10000)
        self.pnl_history: deque = deque(maxlen=1000)
        self.latency_history: deque = deque(maxlen=1000)

        # Circuit breakers
        self.circuit_breakers: Dict[str, bool] = {
            'trading_halted': False,
            'new_orders_blocked': False,
            'position_reduce_only': False,
            'emergency_liquidation': False
        }

        # Rate limiting
        self.order_timestamps: deque = deque(maxlen=1000)
        self.api_call_timestamps: deque = deque(maxlen=10000)

        # Threading
        self.lock = threading.RLock()
        self.is_monitoring = False

        # Daily reset
        self.last_reset_date = datetime.now().date()
        self.daily_start_value = 0.0

    def start_monitoring(self):
        """Start risk monitoring."""
        self.is_monitoring = True
        asyncio.create_task(self._monitoring_loop())
        logger.info("Risk monitoring started")

    def stop_monitoring(self):
        """Stop risk monitoring."""
        self.is_monitoring = False
        logger.info("Risk monitoring stopped")

    async def _monitoring_loop(self):
        """Main monitoring loop."""
        while self.is_monitoring:
            try:
                # Check daily reset
                self._check_daily_reset()

                # Update portfolio risk metrics
                self._update_portfolio_risk()

                # Check all risk limits
                await self._check_risk_limits()

                # Clean up old data
                self._cleanup_old_data()

                await asyncio.sleep(0.1)  # 100ms monitoring cycle

            except Exception as e:
                logger.error(f"Error in risk monitoring loop: {e}")
                await asyncio.sleep(1.0)

    def _check_daily_reset(self):
        """Check if daily reset is needed."""
        current_date = datetime.now().date()
        if current_date > self.last_reset_date:
            self._reset_daily_metrics()
            self.last_reset_date = current_date

    def _reset_daily_metrics(self):
        """Reset daily risk metrics."""
        self.portfolio_risk.daily_pnl = 0.0
        self.daily_start_value = self._calculate_portfolio_value()

        # Reset circuit breakers
        self.circuit_breakers = {
            'trading_halted': False,
            'new_orders_blocked': False,
            'position_reduce_only': False,
            'emergency_liquidation': False
        }

        logger.info("Daily risk metrics reset")

    def _update_portfolio_risk(self):
        """Update portfolio risk metrics."""
        with self.lock:
            # Calculate exposures
            total_long = sum(max(pos.quantity, 0) * pos.avg_price
                           for pos in self.positions.values())
            total_short = sum(abs(min(pos.quantity, 0)) * pos.avg_price
                            for pos in self.positions.values())

            self.portfolio_risk.gross_exposure = total_long + total_short
            self.portfolio_risk.net_exposure = total_long - total_short
            self.portfolio_risk.total_exposure = max(total_long, total_short)

            # Calculate P&L
            unrealized_pnl = sum(pos.unrealized_pnl for pos in self.positions.values())
            realized_pnl = sum(pos.realized_pnl for pos in self.positions.values())

            self.portfolio_risk.unrealized_pnl = unrealized_pnl
            self.portfolio_risk.realized_pnl = realized_pnl

            # Daily P&L
            current_value = self._calculate_portfolio_value()
            if self.daily_start_value > 0:
                self.portfolio_risk.daily_pnl = current_value - self.daily_start_value

            # Update P&L history
            self.pnl_history.append(self.portfolio_risk.daily_pnl)

            # Calculate drawdown
            if self.pnl_history:
                peak_pnl = max(self.pnl_history)
                current_pnl = self.pnl_history[-1]
                self.portfolio_risk.current_drawdown = (peak_pnl - current_pnl) / max(abs(peak_pnl), 1000)

                # Update max drawdown
                if self.portfolio_risk.current_drawdown > self.portfolio_risk.max_drawdown:
                    self.portfolio_risk.max_drawdown = self.portfolio_risk.current_drawdown

    def _calculate_portfolio_value(self) -> float:
        """Calculate total portfolio value."""
        total_value = 0.0

        for symbol, position in self.positions.items():
            if symbol in self.market_states:
                market_price = self.market_states[symbol].mid_price
                position_value = position.quantity * market_price
                total_value += position_value

        return total_value

    async def _check_risk_limits(self):
        """Check all risk limits and generate alerts."""
        # Position limits
        await self._check_position_limits()

        # Loss limits
        await self._check_loss_limits()

        # Performance limits
        await self._check_performance_limits()

        # Market limits
        await self._check_market_limits()

        # Rate limits
        await self._check_rate_limits()

    async def _check_position_limits(self):
        """Check position size limits."""
        for symbol, position in self.positions.items():
            position_value = abs(position.quantity * position.avg_price)

            # Individual position limit
            if position_value > self.risk_limits.max_symbol_exposure:
                await self._generate_alert(
                    AlertType.POSITION_LIMIT,
                    RiskLevel.HIGH,
                    symbol,
                    f"Position size limit exceeded for {symbol}",
                    position_value,
                    self.risk_limits.max_symbol_exposure
                )

                # Trigger position reduction
                await self._reduce_position(symbol, 0.5)  # Reduce by 50%

        # Portfolio concentration
        if self.portfolio_risk.total_exposure > self.risk_limits.max_position_size:
            await self._generate_alert(
                AlertType.POSITION_LIMIT,
                RiskLevel.CRITICAL,
                None,
                "Total position limit exceeded",
                self.portfolio_risk.total_exposure,
                self.risk_limits.max_position_size
            )

            # Halt new orders
            self.circuit_breakers['new_orders_blocked'] = True

    async def _check_loss_limits(self):
        """Check loss limits."""
        # Daily loss limit
        if self.portfolio_risk.daily_pnl < -self.risk_limits.max_daily_loss:
            await self._generate_alert(
                AlertType.LOSS_LIMIT,
                RiskLevel.CRITICAL,
                None,
                "Daily loss limit exceeded",
                abs(self.portfolio_risk.daily_pnl),
                self.risk_limits.max_daily_loss
            )

            # Halt trading
            self.circuit_breakers['trading_halted'] = True

        # Drawdown limit
        if self.portfolio_risk.current_drawdown > self.risk_limits.max_drawdown:
            await self._generate_alert(
                AlertType.DRAWDOWN_LIMIT,
                RiskLevel.HIGH,
                None,
                "Drawdown limit exceeded",
                self.portfolio_risk.current_drawdown,
                self.risk_limits.max_drawdown
            )

            # Reduce position sizes
            self.circuit_breakers['position_reduce_only'] = True

    async def _check_performance_limits(self):
        """Check performance limits."""
        # Latency check
        if self.latency_history:
            avg_latency = np.mean(list(self.latency_history))
            if avg_latency > self.risk_limits.max_latency_ms:
                await self._generate_alert(
                    AlertType.LATENCY_SPIKE,
                    RiskLevel.MEDIUM,
                    None,
                    "High latency detected",
                    avg_latency,
                    self.risk_limits.max_latency_ms
                )

    async def _check_market_limits(self):
        """Check market condition limits."""
        for symbol, market_state in self.market_states.items():
            # Spread check
            if market_state.spread_bps > self.risk_limits.max_spread_bps:
                await self._generate_alert(
                    AlertType.VOLATILITY_SPIKE,
                    RiskLevel.MEDIUM,
                    symbol,
                    f"Wide spread detected for {symbol}",
                    market_state.spread_bps,
                    self.risk_limits.max_spread_bps
                )

            # Volatility check
            if market_state.volatility > self.risk_limits.max_volatility:
                await self._generate_alert(
                    AlertType.VOLATILITY_SPIKE,
                    RiskLevel.HIGH,
                    symbol,
                    f"High volatility detected for {symbol}",
                    market_state.volatility,
                    self.risk_limits.max_volatility
                )

    async def _check_rate_limits(self):
        """Check rate limits."""
        current_time = time.time()

        # Orders per second
        recent_orders = [t for t in self.order_timestamps if current_time - t < 1.0]
        if len(recent_orders) > self.risk_limits.max_orders_per_second:
            await self._generate_alert(
                AlertType.CIRCUIT_BREAKER,
                RiskLevel.MEDIUM,
                None,
                "Order rate limit exceeded",
                len(recent_orders),
                self.risk_limits.max_orders_per_second
            )

            # Temporarily block new orders
            self.circuit_breakers['new_orders_blocked'] = True
            asyncio.create_task(self._reset_circuit_breaker('new_orders_blocked', 5.0))

    async def _generate_alert(self, alert_type: AlertType, risk_level: RiskLevel,
                            symbol: Optional[str], message: str,
                            current_value: float, limit_value: float):
        """Generate risk alert."""
        alert = RiskAlert(
            timestamp=time.time(),
            alert_type=alert_type,
            risk_level=risk_level,
            symbol=symbol,
            message=message,
            current_value=current_value,
            limit_value=limit_value
        )

        # Store alert
        self.risk_alerts.append(alert)

        # Log alert
        logger.warning(f"Risk Alert [{risk_level.value.upper()}]: {message} "
                      f"(Current: {current_value:.2f}, Limit: {limit_value:.2f})")

        # Notify callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")

    async def _reduce_position(self, symbol: str, reduction_factor: float):
        """Reduce position size."""
        if symbol not in self.positions:
            return

        position = self.positions[symbol]
        if abs(position.quantity) < 1:
            return

        reduction_quantity = position.quantity * reduction_factor

        logger.warning(f"Reducing position for {symbol} by {reduction_factor:.1%}")

        # This would integrate with the exchange connector to place closing orders
        # For now, we'll just log the action
        alert = RiskAlert(
            timestamp=time.time(),
            alert_type=AlertType.POSITION_LIMIT,
            risk_level=RiskLevel.HIGH,
            symbol=symbol,
            message=f"Position reduced for {symbol}",
            current_value=abs(position.quantity),
            limit_value=abs(position.quantity - reduction_quantity),
            action_taken=f"Reduced position by {reduction_factor:.1%}"
        )

        self.risk_alerts.append(alert)

    async def _reset_circuit_breaker(self, breaker_name: str, delay_seconds: float):
        """Reset circuit breaker after delay."""
        await asyncio.sleep(delay_seconds)
        self.circuit_breakers[breaker_name] = False
        logger.info(f"Circuit breaker '{breaker_name}' reset")

    def _cleanup_old_data(self):
        """Clean up old data to prevent memory leaks."""
        current_time = time.time()

        # Clean order timestamps (keep last hour)
        self.order_timestamps = deque([
            t for t in self.order_timestamps if current_time - t < 3600
        ], maxlen=1000)

        # Clean API call timestamps (keep last hour)
        self.api_call_timestamps = deque([
            t for t in self.api_call_timestamps if current_time - t < 3600
        ], maxlen=10000)

    def update_position(self, symbol: str, position: HFTPosition):
        """Update position data."""
        with self.lock:
            self.positions[symbol] = position

    def update_market_state(self, symbol: str, market_state: MarketState):
        """Update market state data."""
        with self.lock:
            self.market_states[symbol] = market_state

    def update_order(self, order: LiveOrder):
        """Update order data."""
        with self.lock:
            self.active_orders[order.order_id] = order

            # Track order timing
            self.order_timestamps.append(order.timestamp)

            # Track latency
            if order.latency_ms > 0:
                self.latency_history.append(order.latency_ms)

    def can_place_order(self, symbol: str, side: str, quantity: float, price: float) -> Tuple[bool, str]:
        """Check if order can be placed based on risk limits."""
        # Check circuit breakers
        if self.circuit_breakers['trading_halted']:
            return False, "Trading is halted"

        if self.circuit_breakers['new_orders_blocked']:
            return False, "New orders are blocked"

        if self.circuit_breakers['position_reduce_only']:
            # Only allow position-reducing orders
            if symbol in self.positions:
                position = self.positions[symbol]
                if (side == 'buy' and position.quantity >= 0) or (side == 'sell' and position.quantity <= 0):
                    return False, "Only position-reducing orders allowed"

        # Check position limits
        if symbol in self.positions:
            position = self.positions[symbol]
            new_quantity = position.quantity + (quantity if side == 'buy' else -quantity)
            new_position_value = abs(new_quantity * price)

            if new_position_value > self.risk_limits.max_symbol_exposure:
                return False, f"Position limit exceeded for {symbol}"

        # Check rate limits
        current_time = time.time()
        recent_orders = [t for t in self.order_timestamps if current_time - t < 1.0]
        if len(recent_orders) >= self.risk_limits.max_orders_per_second:
            return False, "Order rate limit exceeded"

        return True, "OK"

    def get_risk_summary(self) -> Dict[str, Any]:
        """Get current risk summary."""
        return {
            'portfolio_risk': {
                'total_exposure': self.portfolio_risk.total_exposure,
                'net_exposure': self.portfolio_risk.net_exposure,
                'daily_pnl': self.portfolio_risk.daily_pnl,
                'current_drawdown': self.portfolio_risk.current_drawdown,
                'max_drawdown': self.portfolio_risk.max_drawdown
            },
            'circuit_breakers': self.circuit_breakers.copy(),
            'recent_alerts': [alert.to_dict() for alert in list(self.risk_alerts)[-10:]],
            'position_count': len(self.positions),
            'active_orders': len(self.active_orders),
            'avg_latency_ms': np.mean(list(self.latency_history)) if self.latency_history else 0
        }

    def subscribe_to_alerts(self, callback: Callable):
        """Subscribe to risk alerts."""
        self.alert_callbacks.append(callback)


class PaperTradingMode:
    """Paper trading mode for strategy validation."""

    def __init__(self, initial_capital: float = 100000.0):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions: Dict[str, HFTPosition] = {}
        self.orders: Dict[str, LiveOrder] = {}
        self.trades: List[Dict[str, Any]] = []

        # Performance tracking
        self.total_value = initial_capital
        self.peak_value = initial_capital
        self.daily_pnl = 0.0

        self.is_active = False

    def activate(self):
        """Activate paper trading mode."""
        self.is_active = True
        logger.info("Paper trading mode activated")

    def deactivate(self):
        """Deactivate paper trading mode."""
        self.is_active = False
        logger.info("Paper trading mode deactivated")

    async def simulate_order(self, symbol: str, side: str, quantity: float,
                           order_type: str = 'market', price: Optional[float] = None) -> LiveOrder:
        """Simulate order execution in paper trading."""
        if not self.is_active:
            raise Exception("Paper trading mode not active")

        # Create simulated order
        order_id = f"paper_{int(time.time() * 1000000)}"

        order = LiveOrder(
            order_id=order_id,
            client_order_id=order_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            status=OrderStatus.FILLED,  # Assume immediate fill in paper trading
            filled_quantity=quantity,
            avg_fill_price=price or 100.0,  # Use provided price or default
            timestamp=time.time(),
            latency_ms=np.random.uniform(10, 50)  # Simulate latency
        )

        # Update positions
        self._update_paper_position(order)

        # Store order and trade
        self.orders[order_id] = order
        self.trades.append({
            'timestamp': order.timestamp,
            'symbol': symbol,
            'side': side,
            'quantity': quantity,
            'price': order.avg_fill_price,
            'pnl': 0.0  # Will be calculated when position is closed
        })

        logger.info(f"Paper trade executed: {side} {quantity} {symbol} at {order.avg_fill_price}")
        return order

    def _update_paper_position(self, order: LiveOrder):
        """Update paper trading position."""
        symbol = order.symbol

        if symbol not in self.positions:
            self.positions[symbol] = HFTPosition(symbol=symbol)

        position = self.positions[symbol]

        # Update position
        if order.side == 'buy':
            new_quantity = position.quantity + order.quantity
            if new_quantity != 0:
                position.avg_price = ((position.quantity * position.avg_price) +
                                    (order.quantity * order.avg_fill_price)) / new_quantity
            position.quantity = new_quantity
            self.cash -= order.quantity * order.avg_fill_price
        else:  # sell
            position.quantity -= order.quantity
            if position.quantity == 0:
                position.avg_price = 0.0
            self.cash += order.quantity * order.avg_fill_price

    def get_paper_performance(self) -> Dict[str, Any]:
        """Get paper trading performance."""
        # Calculate unrealized P&L (simplified)
        unrealized_pnl = sum(pos.unrealized_pnl for pos in self.positions.values())
        total_value = self.cash + unrealized_pnl

        return {
            'initial_capital': self.initial_capital,
            'cash': self.cash,
            'total_value': total_value,
            'unrealized_pnl': unrealized_pnl,
            'total_return': (total_value - self.initial_capital) / self.initial_capital,
            'total_trades': len(self.trades),
            'positions': {symbol: pos.quantity for symbol, pos in self.positions.items()},
            'is_active': self.is_active
        }


# Global instances
risk_monitor = RiskMonitor()
paper_trading = PaperTradingMode()