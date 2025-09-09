# Real-time Data Flow Documentation

## Overview

The trading platform implements a comprehensive real-time data flow system that connects the frontend, backend, and Delta Exchange WebSocket APIs to provide live market data updates.

## Architecture

```
Delta Exchange WebSocket ←→ Backend WebSocket Client ←→ Real-time Service ←→ Connection Manager ←→ Frontend WebSocket
```

### Components

1. **Delta Exchange WebSocket Client** (`backend/app/websocket/delta_ws_client.py`)
   - Connects to Delta Exchange WebSocket API
   - Handles ticker, orderbook, and trade updates
   - Manages reconnection and error handling
   - Processes raw market data

2. **Real-time Service** (`backend/app/services/realtime_service.py`)
   - Coordinates data flow between components
   - Implements data throttling and caching
   - Manages symbol subscriptions
   - Provides health monitoring

3. **Connection Manager** (`backend/app/websocket/connection_manager.py`)
   - Manages client WebSocket connections
   - Handles user subscriptions
   - Broadcasts data to subscribers
   - Tracks connection metadata

4. **WebSocket Server** (`backend/app/websocket/server.py`)
   - Provides WebSocket endpoint for frontend
   - Handles authentication
   - Routes messages to handlers

5. **Frontend WebSocket Store** (`frontend/src/lib/stores/websocket-store.ts`)
   - Manages WebSocket connection state
   - Handles real-time data updates
   - Provides subscription management
   - Implements auto-reconnection

## Data Flow

### 1. Connection Establishment

```mermaid
sequenceDiagram
    participant F as Frontend
    participant B as Backend WS
    participant R as Real-time Service
    participant D as Delta Exchange

    F->>B: Connect with JWT token
    B->>B: Authenticate user
    B->>F: Connection accepted
    R->>D: Connect to Delta Exchange
    D->>R: Connection established
```

### 2. Symbol Subscription

```mermaid
sequenceDiagram
    participant F as Frontend
    participant B as Backend WS
    participant R as Real-time Service
    participant D as Delta Exchange

    F->>B: Subscribe to BTCUSDT
    B->>R: Subscribe to symbol
    R->>D: Subscribe to ticker/orderbook/trades
    D->>R: Subscription confirmed
    R->>B: Send initial data
    B->>F: Subscription confirmed + initial data
```

### 3. Real-time Data Updates

```mermaid
sequenceDiagram
    participant D as Delta Exchange
    participant R as Real-time Service
    participant B as Backend WS
    participant F as Frontend

    D->>R: Ticker update
    R->>R: Process & throttle
    R->>B: Broadcast to subscribers
    B->>F: Send ticker update

    D->>R: Orderbook update
    R->>R: Process & throttle
    R->>B: Broadcast to subscribers
    B->>F: Send orderbook update

    D->>R: Trade update
    R->>B: Broadcast to subscribers
    B->>F: Send trade update
```

## Message Types

### Frontend → Backend

```typescript
// Subscribe to symbol
{
  type: "subscribe",
  data: { symbol: "BTCUSDT" }
}

// Unsubscribe from symbol
{
  type: "unsubscribe",
  data: { symbol: "BTCUSDT" }
}

// Ping for connection health
{
  type: "ping"
}
```

### Backend → Frontend

```typescript
// Ticker update
{
  type: "ticker_update",
  data: {
    symbol: "BTCUSDT",
    price: 45000.50,
    change_24h: 2.5,
    volume: 1234567.89,
    high: 46000.00,
    low: 44000.00,
    timestamp: "2024-01-01T12:00:00Z"
  }
}

// Orderbook update
{
  type: "orderbook_update",
  data: {
    symbol: "BTCUSDT",
    bids: [[45000.00, 1.5], [44999.50, 2.0]],
    asks: [[45000.50, 1.2], [45001.00, 1.8]],
    timestamp: "2024-01-01T12:00:00Z"
  }
}

// Trade update
{
  type: "trade_update",
  data: {
    symbol: "BTCUSDT",
    price: 45000.25,
    size: 0.5,
    side: "buy",
    timestamp: "2024-01-01T12:00:00Z"
  }
}
```

## Configuration

### Backend Settings

```python
# WebSocket settings
WS_RECONNECT_ATTEMPTS = 5
WS_RECONNECT_DELAY = 5  # seconds
WS_HEARTBEAT_INTERVAL = 30  # seconds

# Delta Exchange WebSocket URL
DELTA_WS_URL = "wss://socket.delta.exchange"

# Real-time service settings
TICKER_UPDATE_INTERVAL = 1.0  # seconds
ORDERBOOK_UPDATE_INTERVAL = 0.5  # seconds
```

### Frontend Settings

```typescript
// WebSocket URL
NEXT_PUBLIC_WS_URL = "ws://localhost:8000"

// Reconnection settings
maxReconnectAttempts = 5
reconnectDelay = exponential backoff (2^n seconds)
```

## Error Handling

### Connection Errors

1. **Authentication Failure**: Invalid JWT token
2. **Network Issues**: Connection timeouts, network interruptions
3. **Rate Limiting**: Too many connections or requests
4. **Server Errors**: Backend service unavailable

### Recovery Mechanisms

1. **Auto-reconnection**: Exponential backoff strategy
2. **Subscription Recovery**: Re-subscribe to symbols after reconnection
3. **Error Notifications**: User-friendly error messages
4. **Fallback Data**: Use cached data when real-time updates fail

## Performance Optimizations

### Data Throttling

- **Ticker Updates**: Limited to 1 update per second per symbol
- **Orderbook Updates**: Limited to 2 updates per second per symbol
- **Trade Updates**: No throttling (immediate broadcast)

### Caching

- **Ticker Cache**: Store latest ticker data for throttling
- **Orderbook Cache**: Store latest orderbook data for throttling
- **Connection Metadata**: Track connection health and statistics

### Resource Management

- **Connection Pooling**: Reuse WebSocket connections
- **Memory Cleanup**: Periodic cleanup of old cached data
- **Background Tasks**: Health monitoring and maintenance

## Monitoring & Debugging

### Health Checks

```bash
# Check real-time service health
GET /api/v1/realtime/health

# Get connection statistics
GET /api/v1/realtime/stats

# Get active symbols
GET /api/v1/realtime/active-symbols
```

### Debug Tools

1. **WebSocket Debug Component**: Frontend debugging interface
2. **Test Script**: Backend real-time flow testing
3. **Logging**: Comprehensive logging at all levels
4. **Metrics**: Connection counts, message rates, error rates

### Common Issues

1. **No Data Received**
   - Check WebSocket connection status
   - Verify symbol subscription
   - Check Delta Exchange connection

2. **Slow Updates**
   - Review throttling settings
   - Check network latency
   - Monitor server resources

3. **Connection Drops**
   - Check authentication tokens
   - Review network stability
   - Monitor server logs

## Testing

### Manual Testing

1. Use the WebSocket Debug component in development mode
2. Subscribe to different symbols and verify data flow
3. Test connection recovery by disconnecting network

### Automated Testing

```bash
# Run the real-time flow test
python backend/test_realtime_flow.py
```

### Load Testing

- Test with multiple concurrent connections
- Verify performance under high message volume
- Monitor resource usage and response times

## Security Considerations

1. **Authentication**: JWT token validation for all connections
2. **Rate Limiting**: Prevent abuse and DoS attacks
3. **Input Validation**: Sanitize all incoming messages
4. **Connection Limits**: Limit connections per user
5. **Error Information**: Don't expose sensitive system details

## Future Enhancements

1. **Message Compression**: Reduce bandwidth usage
2. **Binary Protocol**: Faster message serialization
3. **Horizontal Scaling**: Support multiple backend instances
4. **Advanced Caching**: Redis-based distributed caching
5. **Analytics**: Real-time usage analytics and monitoring
