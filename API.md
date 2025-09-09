# HFT Trading System - API Documentation

## Overview

The HFT Trading System provides a comprehensive REST API with 31 endpoints covering all aspects of high-frequency trading operations. All endpoints are fully integrated with the frontend interface.

## Base URL

```
Development: http://localhost:8000/api/v1
Production: https://api.yourdomain.com/api/v1
```

## Authentication

All API endpoints require JWT authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your-jwt-token>
```

## API Endpoints

### System Management

#### Get System Status
```http
GET /hft/system/status
```

**Response:**
```json
{
  "status": "healthy",
  "uptime": 3600,
  "version": "1.0.0",
  "components": {
    "database": "healthy",
    "websocket": "healthy",
    "exchanges": "connected"
  }
}
```

#### System Shutdown
```http
POST /hft/system/shutdown
```

**Response:**
```json
{
  "message": "System shutdown initiated",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

### Market Data

#### Submit Tick Data
```http
POST /hft/market-data/tick
```

**Request Body:**
```json
{
  "symbol": "BTCUSDT",
  "price": 50000.0,
  "size": 1.0,
  "side": "buy",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

**Response:**
```json
{
  "tick_processed": true,
  "tick_id": "tick_123456",
  "processing_time_ms": 0.5
}
```

#### Submit Level 2 Data
```http
POST /hft/market-data/level2
```

**Request Body:**
```json
{
  "symbol": "BTCUSDT",
  "bids": [
    {"price": 49999.0, "size": 1.5},
    {"price": 49998.0, "size": 2.0}
  ],
  "asks": [
    {"price": 50001.0, "size": 1.2},
    {"price": 50002.0, "size": 1.8}
  ],
  "timestamp": "2024-01-01T12:00:00Z"
}
```

#### Get Market Data Performance
```http
GET /hft/market-data/performance
```

**Response:**
```json
{
  "ticks_processed": 1000000,
  "avg_processing_time_ms": 0.3,
  "throughput_per_second": 10000,
  "last_update": "2024-01-01T12:00:00Z"
}
```

### Order Book Management

#### Get Order Book Snapshot
```http
GET /hft/order-book/{symbol}/snapshot?depth=10
```

**Parameters:**
- `symbol`: Trading symbol (e.g., BTCUSDT)
- `depth`: Number of levels to return (default: 10)

**Response:**
```json
{
  "symbol": "BTCUSDT",
  "timestamp": "2024-01-01T12:00:00Z",
  "order_book": {
    "bids": [
      {"price": 49999.0, "size": 1.5, "orders": 3},
      {"price": 49998.0, "size": 2.0, "orders": 5}
    ],
    "asks": [
      {"price": 50001.0, "size": 1.2, "orders": 2},
      {"price": 50002.0, "size": 1.8, "orders": 4}
    ]
  }
}
```

#### Execute Market Order
```http
POST /hft/order-book/{symbol}/market-order?side=buy&size=1.0
```

**Parameters:**
- `symbol`: Trading symbol
- `side`: Order side (buy/sell)
- `size`: Order size

**Response:**
```json
{
  "order_id": "order_123456",
  "status": "filled",
  "executed_price": 50000.0,
  "executed_size": 1.0,
  "execution_time_ms": 2.5
}
```

#### Get Order Book Statistics
```http
GET /hft/order-book/statistics
```

**Response:**
```json
{
  "total_orders": 50000,
  "avg_spread_bps": 2.5,
  "market_depth": {
    "BTCUSDT": 1000000,
    "ETHUSDT": 500000
  },
  "update_frequency_hz": 1000
}
```

### Execution Engine

#### Submit Order
```http
POST /hft/execution/order
```

**Request Body:**
```json
{
  "symbol": "BTCUSDT",
  "side": "buy",
  "type": "limit",
  "size": 1.0,
  "price": 49999.0,
  "time_in_force": "GTC"
}
```

**Response:**
```json
{
  "order_id": "order_123456",
  "status": "pending",
  "created_at": "2024-01-01T12:00:00Z"
}
```

#### Get Orders
```http
GET /hft/execution/orders?status=active&limit=100
```

**Response:**
```json
{
  "orders": [
    {
      "order_id": "order_123456",
      "symbol": "BTCUSDT",
      "side": "buy",
      "type": "limit",
      "size": 1.0,
      "price": 49999.0,
      "status": "active",
      "created_at": "2024-01-01T12:00:00Z"
    }
  ],
  "total": 1,
  "page": 1
}
```

#### Cancel Order
```http
DELETE /hft/execution/order/{order_id}
```

**Response:**
```json
{
  "order_id": "order_123456",
  "status": "cancelled",
  "cancelled_at": "2024-01-01T12:00:00Z"
}
```

#### Get Execution Performance
```http
GET /hft/execution/performance
```

**Response:**
```json
{
  "total_orders": 10000,
  "fill_rate": 0.95,
  "avg_execution_time_ms": 5.2,
  "slippage_bps": 1.2,
  "last_24h": {
    "orders": 1000,
    "volume": 50000000
  }
}
```

### Strategy Management

#### Create Strategy
```http
POST /hft/strategies
```

**Request Body:**
```json
{
  "name": "Market Making Strategy",
  "type": "market_making",
  "symbols": ["BTCUSDT", "ETHUSDT"],
  "parameters": {
    "spread_target": 0.001,
    "position_limit": 1000,
    "risk_limit": 0.02
  }
}
```

#### List Strategies
```http
GET /hft/strategies
```

#### Update Strategy
```http
PUT /hft/strategies/{strategy_id}
```

#### Delete Strategy
```http
DELETE /hft/strategies/{strategy_id}
```

### Backtesting Engine

#### Run Backtest
```http
POST /hft/backtesting/run
```

**Request Body:**
```json
{
  "strategy_type": "market_making",
  "symbols": ["BTCUSDT"],
  "start_date": "2024-01-01",
  "end_date": "2024-01-31",
  "initial_capital": 100000,
  "strategy_params": {
    "spread_target": 0.001,
    "position_limit": 1000
  },
  "tick_data": []
}
```

**Response:**
```json
{
  "backtest_id": "bt_123456",
  "status": "running",
  "estimated_completion": "2024-01-01T12:05:00Z"
}
```

#### Get Backtest Results
```http
GET /hft/backtesting/results/{backtest_id}
```

**Response:**
```json
{
  "backtest_id": "bt_123456",
  "status": "completed",
  "results": {
    "total_return": 0.15,
    "sharpe_ratio": 2.1,
    "max_drawdown": 0.05,
    "win_rate": 0.65,
    "total_trades": 1000,
    "profit_factor": 1.8
  },
  "performance_chart": "base64_encoded_chart_data"
}
```

#### Get Backtest History
```http
GET /hft/backtesting/history?limit=50
```

### Optimization Engine

#### Run Optimization
```http
POST /hft/optimization/run
```

**Request Body:**
```json
{
  "strategy_type": "market_making",
  "symbols": ["BTCUSDT"],
  "optimization_params": {
    "spread_target": {"min": 0.0005, "max": 0.002},
    "position_limit": {"min": 500, "max": 2000}
  },
  "objective": "sharpe_ratio",
  "generations": 50,
  "population_size": 100
}
```

#### Get Optimization Results
```http
GET /hft/optimization/results/{optimization_id}
```

#### Get Optimization Progress
```http
GET /hft/optimization/progress/{optimization_id}
```

### Risk Management

#### Configure Risk Limits
```http
POST /hft/risk/configure
```

**Request Body:**
```json
{
  "max_position_size": 10000,
  "max_daily_loss": 5000,
  "max_drawdown": 0.1,
  "max_latency_ms": 100
}
```

#### Start Risk Monitoring
```http
POST /hft/risk/start-monitoring
```

#### Stop Risk Monitoring
```http
POST /hft/risk/stop-monitoring
```

#### Get Risk Status
```http
GET /hft/risk/status
```

### Exchange Connectivity

#### Connect to Exchange
```http
POST /hft/exchanges/connect
```

#### Disconnect from Exchange
```http
POST /hft/exchanges/disconnect
```

#### Get Exchange Status
```http
GET /hft/exchanges/status
```

### Paper Trading

#### Start Paper Trading
```http
POST /hft/paper-trading/start
```

#### Stop Paper Trading
```http
POST /hft/paper-trading/stop
```

#### Get Paper Portfolio
```http
GET /hft/paper-trading/portfolio
```

### Latency Optimization

#### Get Latency Report
```http
GET /hft/latency/report
```

**Response:**
```json
{
  "avg_latency_ms": 2.5,
  "p95_latency_ms": 5.0,
  "p99_latency_ms": 8.0,
  "network_latency_ms": 1.0,
  "processing_latency_ms": 1.5,
  "recommendations": [
    "Consider upgrading network connection",
    "Optimize database queries"
  ]
}
```

## WebSocket Events

The system supports real-time data streaming via WebSocket with the following message types:

- `market_data` - Real-time market tick data
- `order_book` - Order book updates
- `risk_alert` - Risk management alerts
- `system_status` - System health updates
- `portfolio_update` - Portfolio changes
- `backtest_progress` - Backtesting progress
- `optimization_progress` - Optimization progress
- `order_update` - Order status changes
- `position_update` - Position changes
- `latency_update` - Latency metrics
- `strategy_signal` - Trading signals

## Error Handling

All API endpoints return standardized error responses:

```json
{
  "error": {
    "code": "INVALID_PARAMETER",
    "message": "Invalid symbol format",
    "details": {
      "parameter": "symbol",
      "expected": "BTCUSDT format"
    }
  },
  "timestamp": "2024-01-01T12:00:00Z",
  "request_id": "req_123456"
}
```

## Rate Limits

- **API Requests**: 1000 requests per minute per IP
- **WebSocket Connections**: 50 concurrent connections per user
- **Order Submissions**: 100 orders per second per user

## Support

For API support and questions:
- Check the [System Architecture](SYSTEM_ARCHITECTURE.md) documentation
- Review the [Deployment Guide](DEPLOYMENT_GUIDE.md) for setup instructions
- Report issues via GitHub Issues
