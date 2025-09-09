"""
Database models for the trading platform.
"""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import (
    Boolean, Column, DateTime, Enum as SQLEnum, ForeignKey,
    Integer, Numeric, String, Text, Index, JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


class OrderSide(str, Enum):
    """Order side enumeration."""
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    """Order type enumeration."""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"
    TAKE_PROFIT = "take_profit"


class OrderStatus(str, Enum):
    """Order status enumeration."""
    PENDING = "pending"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    EXPIRED = "expired"


class User(Base):
    """User model."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)

    # API credentials (encrypted)
    delta_api_key = Column(Text, nullable=True)
    delta_api_secret = Column(Text, nullable=True)

    # User preferences
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    risk_management_enabled = Column(Boolean, default=True)
    default_leverage = Column(Integer, default=1)
    max_position_size = Column(Numeric(20, 8), default=10000.0)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    orders = relationship("Order", back_populates="user", cascade="all, delete-orphan")
    positions = relationship("Position", back_populates="user", cascade="all, delete-orphan")
    trades = relationship("Trade", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}')>"


class Order(Base):
    """Order model."""
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Order details
    symbol = Column(String(20), nullable=False, index=True)
    side = Column(SQLEnum(OrderSide), nullable=False)
    type = Column(SQLEnum(OrderType), nullable=False)
    status = Column(SQLEnum(OrderStatus), default=OrderStatus.PENDING, index=True)

    # Quantities and prices
    quantity = Column(Numeric(20, 8), nullable=False)
    filled_quantity = Column(Numeric(20, 8), default=0)
    remaining_quantity = Column(Numeric(20, 8), nullable=False)

    price = Column(Numeric(20, 8), nullable=True)  # Null for market orders
    stop_price = Column(Numeric(20, 8), nullable=True)  # For stop orders
    average_fill_price = Column(Numeric(20, 8), nullable=True)

    # External references
    delta_order_id = Column(String(100), unique=True, index=True, nullable=True)
    client_order_id = Column(String(100), unique=True, index=True, nullable=True)

    # Order metadata
    time_in_force = Column(String(10), default="GTC")  # GTC, IOC, FOK
    reduce_only = Column(Boolean, default=False)
    post_only = Column(Boolean, default=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    filled_at = Column(DateTime(timezone=True), nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    user = relationship("User", back_populates="orders")
    trades = relationship("Trade", back_populates="order", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index('ix_orders_user_symbol', 'user_id', 'symbol'),
        Index('ix_orders_user_status', 'user_id', 'status'),
        Index('ix_orders_created_at', 'created_at'),
    )

    def __repr__(self):
        return f"<Order(id={self.id}, symbol='{self.symbol}', side='{self.side}', status='{self.status}')>"


class Position(Base):
    """Position model."""
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Position details
    symbol = Column(String(20), nullable=False, index=True)
    size = Column(Numeric(20, 8), nullable=False)  # Positive for long, negative for short
    entry_price = Column(Numeric(20, 8), nullable=False)
    mark_price = Column(Numeric(20, 8), nullable=True)

    # P&L calculations
    unrealized_pnl = Column(Numeric(20, 8), default=0)
    realized_pnl = Column(Numeric(20, 8), default=0)

    # Risk management
    leverage = Column(Integer, default=1)
    margin_used = Column(Numeric(20, 8), nullable=True)
    liquidation_price = Column(Numeric(20, 8), nullable=True)

    # External references
    delta_position_id = Column(String(100), unique=True, index=True, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    closed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    user = relationship("User", back_populates="positions")

    # Indexes
    __table_args__ = (
        Index('ix_positions_user_symbol', 'user_id', 'symbol'),
        Index('ix_positions_updated_at', 'updated_at'),
    )

    def __repr__(self):
        return f"<Position(id={self.id}, symbol='{self.symbol}', size={self.size})>"


class Trade(Base):
    """Trade model."""
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)

    # Trade details
    symbol = Column(String(20), nullable=False, index=True)
    side = Column(SQLEnum(OrderSide), nullable=False)
    quantity = Column(Numeric(20, 8), nullable=False)
    price = Column(Numeric(20, 8), nullable=False)

    # Fees and costs
    fee = Column(Numeric(20, 8), default=0)
    fee_currency = Column(String(10), default="USDT")

    # External references
    delta_trade_id = Column(String(100), unique=True, index=True, nullable=True)
    delta_order_id = Column(String(100), index=True, nullable=True)

    # Strategy reference for autonomous trading
    strategy_id = Column(Integer, ForeignKey("trading_strategies.id"), nullable=True)

    # Timestamps
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # Relationships
    user = relationship("User", back_populates="trades")
    order = relationship("Order", back_populates="trades")
    strategy = relationship("TradingStrategy", back_populates="trades")

    # Indexes
    __table_args__ = (
        Index('ix_trades_user_symbol', 'user_id', 'symbol'),
        Index('ix_trades_user_timestamp', 'user_id', 'timestamp'),
    )

    def __repr__(self):
        return f"<Trade(id={self.id}, symbol='{self.symbol}', quantity={self.quantity}, price={self.price})>"


class MarketData(Base):
    """Market data model."""
    __tablename__ = "market_data"

    id = Column(Integer, primary_key=True, index=True)

    # Market data details
    symbol = Column(String(20), nullable=False, index=True)
    price = Column(Numeric(20, 8), nullable=False)
    volume = Column(Numeric(20, 8), nullable=True)

    # Order book data
    bid = Column(Numeric(20, 8), nullable=True)
    ask = Column(Numeric(20, 8), nullable=True)
    bid_size = Column(Numeric(20, 8), nullable=True)
    ask_size = Column(Numeric(20, 8), nullable=True)

    # Additional market metrics
    high_24h = Column(Numeric(20, 8), nullable=True)
    low_24h = Column(Numeric(20, 8), nullable=True)
    change_24h = Column(Numeric(10, 4), nullable=True)  # Percentage

    # Timestamps
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # Indexes
    __table_args__ = (
        Index('ix_market_data_symbol_timestamp', 'symbol', 'timestamp'),
    )

    def __repr__(self):
        return f"<MarketData(symbol='{self.symbol}', price={self.price}, timestamp={self.timestamp})>"


# Risk Management and Trading Strategy Models

class RiskProfile(str, Enum):
    """Risk profile enumeration."""
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"


class StrategyType(str, Enum):
    """Trading strategy type enumeration."""
    TREND_FOLLOWING = "trend_following"
    MEAN_REVERSION = "mean_reversion"
    MOMENTUM = "momentum"
    SCALPING = "scalping"
    SWING = "swing"
    CUSTOM = "custom"


class StrategyStatus(str, Enum):
    """Strategy status enumeration."""
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"


class RiskManagementRule(Base):
    """Risk management rules and configurations."""
    __tablename__ = "risk_management_rules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)

    # Take Profit/Stop Loss Configuration
    take_profit_enabled = Column(Boolean, default=False)
    take_profit_percentage = Column(Numeric(10, 4))  # Percentage-based TP
    take_profit_absolute = Column(Numeric(20, 8))    # Absolute value TP

    stop_loss_enabled = Column(Boolean, default=False)
    stop_loss_percentage = Column(Numeric(10, 4))    # Percentage-based SL
    stop_loss_absolute = Column(Numeric(20, 8))      # Absolute value SL

    # Trailing Stop Configuration
    trailing_stop_enabled = Column(Boolean, default=False)
    trailing_stop_percentage = Column(Numeric(10, 4))
    trailing_stop_atr_multiplier = Column(Numeric(10, 4))  # ATR-based trailing

    # Scaled Profit Taking
    scaled_profit_enabled = Column(Boolean, default=False)
    scaled_profit_config = Column(JSON)  # JSON config for multiple targets

    # Volatility-Based Adjustments
    volatility_adjustment_enabled = Column(Boolean, default=False)
    atr_period = Column(Integer, default=14)
    atr_multiplier_sl = Column(Numeric(10, 4), default=2.0)
    atr_multiplier_tp = Column(Numeric(10, 4), default=3.0)

    # Risk Profile
    risk_profile = Column(SQLEnum(RiskProfile), default=RiskProfile.BALANCED)
    max_position_size = Column(Numeric(20, 8))
    max_daily_loss = Column(Numeric(20, 8))

    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    strategies = relationship("TradingStrategy", back_populates="risk_rule")

    def __repr__(self):
        return f"<RiskManagementRule(name='{self.name}', profile='{self.risk_profile}')>"


class TradingStrategy(Base):
    """Trading strategy configurations and templates."""
    __tablename__ = "trading_strategies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    strategy_type = Column(SQLEnum(StrategyType), nullable=False)
    status = Column(SQLEnum(StrategyStatus), default=StrategyStatus.ACTIVE)

    # Strategy Configuration
    config = Column(JSON)  # Strategy-specific parameters
    symbols = Column(JSON)  # List of symbols to trade

    # Risk Management
    risk_rule_id = Column(Integer, ForeignKey("risk_management_rules.id"))
    risk_rule = relationship("RiskManagementRule", back_populates="strategies")

    # Performance Tracking
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    total_pnl = Column(Numeric(20, 8), default=0)
    max_drawdown = Column(Numeric(20, 8), default=0)

    # Autonomous Trading Settings
    is_autonomous = Column(Boolean, default=False)
    auto_start_time = Column(String(8))  # HH:MM:SS format
    auto_stop_time = Column(String(8))   # HH:MM:SS format

    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    trades = relationship("Trade", back_populates="strategy")
    performance_records = relationship("StrategyPerformance", back_populates="strategy")

    def __repr__(self):
        return f"<TradingStrategy(name='{self.name}', type='{self.strategy_type}', status='{self.status}')>"


class StrategyPerformance(Base):
    """Daily performance tracking for trading strategies."""
    __tablename__ = "strategy_performance"

    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(Integer, ForeignKey("trading_strategies.id"), nullable=False)
    date = Column(DateTime, nullable=False)

    # Daily Performance Metrics
    trades_count = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    daily_pnl = Column(Numeric(20, 8), default=0)
    daily_return_percentage = Column(Numeric(10, 4), default=0)

    # Risk Metrics
    max_drawdown = Column(Numeric(20, 8), default=0)
    sharpe_ratio = Column(Numeric(10, 4))
    win_rate = Column(Numeric(10, 4))
    avg_win = Column(Numeric(20, 8))
    avg_loss = Column(Numeric(20, 8))

    # Market Conditions
    market_volatility = Column(Numeric(10, 4))  # ATR-based volatility measure

    # Metadata
    created_at = Column(DateTime, default=func.now())

    # Relationships
    strategy = relationship("TradingStrategy", back_populates="performance_records")

    __table_args__ = (
        Index('ix_strategy_performance_strategy_date', 'strategy_id', 'date'),
    )

    def __repr__(self):
        return f"<StrategyPerformance(strategy_id={self.strategy_id}, date={self.date}, pnl={self.daily_pnl})>"