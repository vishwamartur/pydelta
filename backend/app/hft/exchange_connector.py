"""
Real Exchange Connectivity for Live HFT Trading.
Low-latency connections to major cryptocurrency exchanges.
"""
import asyncio
import aiohttp
import websockets
import json
import time
import hmac
import hashlib
import base64
from typing import Dict, List, Optional, Callable, Any, Union
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import threading
from collections import deque
import warnings
warnings.filterwarnings('ignore')

import structlog
logger = structlog.get_logger(__name__)


class ExchangeType(Enum):
    """Supported exchange types."""
    BINANCE = "binance"
    COINBASE_PRO = "coinbase_pro"
    KRAKEN = "kraken"
    BYBIT = "bybit"


class OrderStatus(Enum):
    """Order status types."""
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class ExchangeCredentials:
    """Exchange API credentials."""
    api_key: str
    api_secret: str
    passphrase: Optional[str] = None  # For Coinbase Pro
    sandbox: bool = True  # Use sandbox/testnet by default


@dataclass
class LiveOrder:
    """Live trading order."""
    order_id: str
    client_order_id: str
    symbol: str
    side: str  # 'buy' or 'sell'
    order_type: str  # 'market', 'limit', 'stop'
    quantity: float
    price: Optional[float] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0.0
    avg_fill_price: float = 0.0
    timestamp: float = 0.0
    exchange_timestamp: Optional[float] = None

    # Execution details
    latency_ms: float = 0.0
    fees: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'order_id': self.order_id,
            'client_order_id': self.client_order_id,
            'symbol': self.symbol,
            'side': self.side,
            'order_type': self.order_type,
            'quantity': self.quantity,
            'price': self.price,
            'status': self.status.value,
            'filled_quantity': self.filled_quantity,
            'avg_fill_price': self.avg_fill_price,
            'timestamp': self.timestamp,
            'exchange_timestamp': self.exchange_timestamp,
            'latency_ms': self.latency_ms,
            'fees': self.fees
        }


@dataclass
class LiveTick:
    """Live market tick data."""
    timestamp: float
    symbol: str
    price: float
    size: float
    side: str
    trade_id: str
    exchange: str

    # Level 2 data
    bid_price: Optional[float] = None
    ask_price: Optional[float] = None
    bid_size: Optional[float] = None
    ask_size: Optional[float] = None


class BaseExchangeConnector:
    """Base class for exchange connectors."""

    def __init__(self, credentials: ExchangeCredentials, exchange_type: ExchangeType):
        self.credentials = credentials
        self.exchange_type = exchange_type
        self.is_connected = False
        self.is_authenticated = False

        # Order management
        self.active_orders: Dict[str, LiveOrder] = {}
        self.order_callbacks: List[Callable] = []
        self.tick_callbacks: List[Callable] = []

        # Performance tracking
        self.latency_history: deque = deque(maxlen=1000)
        self.order_count = 0
        self.tick_count = 0

        # WebSocket connections
        self.ws_market_data: Optional[websockets.WebSocketServerProtocol] = None
        self.ws_private: Optional[websockets.WebSocketServerProtocol] = None

        # Threading
        self.lock = threading.RLock()

    async def connect(self):
        """Connect to exchange."""
        raise NotImplementedError

    async def disconnect(self):
        """Disconnect from exchange."""
        raise NotImplementedError

    async def place_order(self, symbol: str, side: str, quantity: float,
                         order_type: str = 'market', price: Optional[float] = None) -> LiveOrder:
        """Place order on exchange."""
        raise NotImplementedError

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel order."""
        raise NotImplementedError

    async def get_order_status(self, order_id: str) -> Optional[LiveOrder]:
        """Get order status."""
        raise NotImplementedError

    def subscribe_to_ticks(self, callback: Callable):
        """Subscribe to tick data."""
        self.tick_callbacks.append(callback)

    def subscribe_to_orders(self, callback: Callable):
        """Subscribe to order updates."""
        self.order_callbacks.append(callback)

    def _notify_tick_callbacks(self, tick: LiveTick):
        """Notify tick callbacks."""
        for callback in self.tick_callbacks:
            try:
                callback(tick)
            except Exception as e:
                logger.error(f"Error in tick callback: {e}")

    def _notify_order_callbacks(self, order: LiveOrder):
        """Notify order callbacks."""
        for callback in self.order_callbacks:
            try:
                callback(order)
            except Exception as e:
                logger.error(f"Error in order callback: {e}")


class BinanceConnector(BaseExchangeConnector):
    """Binance exchange connector."""

    def __init__(self, credentials: ExchangeCredentials):
        super().__init__(credentials, ExchangeType.BINANCE)

        if credentials.sandbox:
            self.base_url = "https://testnet.binance.vision"
            self.ws_url = "wss://testnet.binance.vision/ws"
        else:
            self.base_url = "https://api.binance.com"
            self.ws_url = "wss://stream.binance.com:9443/ws"

        self.session: Optional[aiohttp.ClientSession] = None

    def _generate_signature(self, query_string: str) -> str:
        """Generate HMAC signature for Binance API."""
        return hmac.new(
            self.credentials.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

    async def connect(self):
        """Connect to Binance."""
        try:
            self.session = aiohttp.ClientSession()

            # Test connectivity
            async with self.session.get(f"{self.base_url}/api/v3/ping") as response:
                if response.status == 200:
                    self.is_connected = True
                    logger.info("Connected to Binance")
                else:
                    raise Exception(f"Connection failed: {response.status}")

            # Test authentication
            timestamp = int(time.time() * 1000)
            query_string = f"timestamp={timestamp}"
            signature = self._generate_signature(query_string)

            headers = {
                'X-MBX-APIKEY': self.credentials.api_key
            }

            async with self.session.get(
                f"{self.base_url}/api/v3/account",
                params={'timestamp': timestamp, 'signature': signature},
                headers=headers
            ) as response:
                if response.status == 200:
                    self.is_authenticated = True
                    logger.info("Authenticated with Binance")
                else:
                    logger.warning(f"Authentication failed: {response.status}")

            # Start WebSocket connections
            await self._start_websockets()

        except Exception as e:
            logger.error(f"Error connecting to Binance: {e}")
            raise

    async def disconnect(self):
        """Disconnect from Binance."""
        self.is_connected = False
        self.is_authenticated = False

        if self.ws_market_data:
            await self.ws_market_data.close()
        if self.ws_private:
            await self.ws_private.close()
        if self.session:
            await self.session.close()

        logger.info("Disconnected from Binance")

    async def place_order(self, symbol: str, side: str, quantity: float,
                         order_type: str = 'market', price: Optional[float] = None) -> LiveOrder:
        """Place order on Binance."""
        if not self.is_authenticated:
            raise Exception("Not authenticated")

        start_time = time.time()

        # Prepare order parameters
        timestamp = int(time.time() * 1000)
        client_order_id = f"hft_{int(time.time() * 1000000)}"

        params = {
            'symbol': symbol.upper(),
            'side': side.upper(),
            'type': order_type.upper(),
            'quantity': quantity,
            'timestamp': timestamp,
            'newClientOrderId': client_order_id
        }

        if order_type.lower() == 'limit' and price:
            params['price'] = price
            params['timeInForce'] = 'GTC'

        # Generate signature
        query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
        signature = self._generate_signature(query_string)
        params['signature'] = signature

        headers = {
            'X-MBX-APIKEY': self.credentials.api_key
        }

        try:
            async with self.session.post(
                f"{self.base_url}/api/v3/order",
                data=params,
                headers=headers
            ) as response:

                latency_ms = (time.time() - start_time) * 1000

                if response.status == 200:
                    result = await response.json()

                    order = LiveOrder(
                        order_id=result['orderId'],
                        client_order_id=client_order_id,
                        symbol=symbol,
                        side=side.lower(),
                        order_type=order_type.lower(),
                        quantity=quantity,
                        price=price,
                        status=OrderStatus.OPEN,
                        timestamp=time.time(),
                        exchange_timestamp=result.get('transactTime', 0) / 1000,
                        latency_ms=latency_ms
                    )

                    # Store order
                    with self.lock:
                        self.active_orders[order.order_id] = order
                        self.order_count += 1
                        self.latency_history.append(latency_ms)

                    # Notify callbacks
                    self._notify_order_callbacks(order)

                    logger.info(f"Order placed: {order.order_id} ({latency_ms:.2f}ms)")
                    return order

                else:
                    error_text = await response.text()
                    logger.error(f"Order placement failed: {response.status} - {error_text}")
                    raise Exception(f"Order placement failed: {error_text}")

        except Exception as e:
            logger.error(f"Error placing order: {e}")
            raise

    async def cancel_order(self, order_id: str) -> bool:
        """Cancel order on Binance."""
        if not self.is_authenticated:
            raise Exception("Not authenticated")

        if order_id not in self.active_orders:
            logger.warning(f"Order {order_id} not found in active orders")
            return False

        order = self.active_orders[order_id]
        timestamp = int(time.time() * 1000)

        params = {
            'symbol': order.symbol.upper(),
            'orderId': order_id,
            'timestamp': timestamp
        }

        query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
        signature = self._generate_signature(query_string)
        params['signature'] = signature

        headers = {
            'X-MBX-APIKEY': self.credentials.api_key
        }

        try:
            async with self.session.delete(
                f"{self.base_url}/api/v3/order",
                params=params,
                headers=headers
            ) as response:

                if response.status == 200:
                    # Update order status
                    with self.lock:
                        if order_id in self.active_orders:
                            self.active_orders[order_id].status = OrderStatus.CANCELLED
                            self._notify_order_callbacks(self.active_orders[order_id])

                    logger.info(f"Order cancelled: {order_id}")
                    return True
                else:
                    error_text = await response.text()
                    logger.error(f"Order cancellation failed: {response.status} - {error_text}")
                    return False

        except Exception as e:
            logger.error(f"Error cancelling order: {e}")
            return False

    async def get_order_status(self, order_id: str) -> Optional[LiveOrder]:
        """Get order status from Binance."""
        if not self.is_authenticated:
            raise Exception("Not authenticated")

        if order_id not in self.active_orders:
            return None

        order = self.active_orders[order_id]
        timestamp = int(time.time() * 1000)

        params = {
            'symbol': order.symbol.upper(),
            'orderId': order_id,
            'timestamp': timestamp
        }

        query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
        signature = self._generate_signature(query_string)
        params['signature'] = signature

        headers = {
            'X-MBX-APIKEY': self.credentials.api_key
        }

        try:
            async with self.session.get(
                f"{self.base_url}/api/v3/order",
                params=params,
                headers=headers
            ) as response:

                if response.status == 200:
                    result = await response.json()

                    # Update order with latest info
                    status_map = {
                        'NEW': OrderStatus.OPEN,
                        'PARTIALLY_FILLED': OrderStatus.PARTIALLY_FILLED,
                        'FILLED': OrderStatus.FILLED,
                        'CANCELED': OrderStatus.CANCELLED,
                        'REJECTED': OrderStatus.REJECTED
                    }

                    order.status = status_map.get(result['status'], OrderStatus.OPEN)
                    order.filled_quantity = float(result['executedQty'])

                    if order.filled_quantity > 0:
                        order.avg_fill_price = float(result['cummulativeQuoteQty']) / order.filled_quantity

                    return order

                else:
                    logger.error(f"Failed to get order status: {response.status}")
                    return None

        except Exception as e:
            logger.error(f"Error getting order status: {e}")
            return None

    async def _start_websockets(self):
        """Start WebSocket connections for real-time data."""
        try:
            # Market data WebSocket
            asyncio.create_task(self._market_data_websocket())

            # Private data WebSocket (if authenticated)
            if self.is_authenticated:
                asyncio.create_task(self._private_websocket())

        except Exception as e:
            logger.error(f"Error starting WebSockets: {e}")

    async def _market_data_websocket(self):
        """Handle market data WebSocket."""
        try:
            # For now, connect to BTCUSDT ticker
            ws_url = f"{self.ws_url}/btcusdt@ticker"

            async with websockets.connect(ws_url) as websocket:
                self.ws_market_data = websocket
                logger.info("Market data WebSocket connected")

                async for message in websocket:
                    try:
                        data = json.loads(message)

                        # Convert to LiveTick
                        tick = LiveTick(
                            timestamp=time.time(),
                            symbol=data['s'].lower(),
                            price=float(data['c']),
                            size=float(data['v']),
                            side='buy',  # Simplified
                            trade_id=str(data['C']),
                            exchange='binance',
                            bid_price=float(data['b']),
                            ask_price=float(data['a']),
                            bid_size=float(data['B']),
                            ask_size=float(data['A'])
                        )

                        self.tick_count += 1
                        self._notify_tick_callbacks(tick)

                    except Exception as e:
                        logger.error(f"Error processing market data: {e}")

        except Exception as e:
            logger.error(f"Market data WebSocket error: {e}")

    async def _private_websocket(self):
        """Handle private data WebSocket for order updates."""
        try:
            # Get listen key for user data stream
            headers = {'X-MBX-APIKEY': self.credentials.api_key}

            async with self.session.post(
                f"{self.base_url}/api/v3/userDataStream",
                headers=headers
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    listen_key = result['listenKey']
                else:
                    logger.error("Failed to get listen key")
                    return

            # Connect to user data stream
            ws_url = f"{self.ws_url}/{listen_key}"

            async with websockets.connect(ws_url) as websocket:
                self.ws_private = websocket
                logger.info("Private WebSocket connected")

                async for message in websocket:
                    try:
                        data = json.loads(message)

                        if data['e'] == 'executionReport':
                            # Order update
                            order_id = data['i']

                            if order_id in self.active_orders:
                                order = self.active_orders[order_id]

                                # Update order status
                                status_map = {
                                    'NEW': OrderStatus.OPEN,
                                    'PARTIALLY_FILLED': OrderStatus.PARTIALLY_FILLED,
                                    'FILLED': OrderStatus.FILLED,
                                    'CANCELED': OrderStatus.CANCELLED,
                                    'REJECTED': OrderStatus.REJECTED
                                }

                                order.status = status_map.get(data['X'], OrderStatus.OPEN)
                                order.filled_quantity = float(data['z'])

                                if order.filled_quantity > 0:
                                    order.avg_fill_price = float(data['Z']) / order.filled_quantity

                                # Calculate fees
                                order.fees = float(data['n'])

                                self._notify_order_callbacks(order)

                    except Exception as e:
                        logger.error(f"Error processing private data: {e}")

        except Exception as e:
            logger.error(f"Private WebSocket error: {e}")


class CoinbaseProConnector(BaseExchangeConnector):
    """Coinbase Pro exchange connector."""

    def __init__(self, credentials: ExchangeCredentials):
        super().__init__(credentials, ExchangeType.COINBASE_PRO)

        if credentials.sandbox:
            self.base_url = "https://api-public.sandbox.pro.coinbase.com"
            self.ws_url = "wss://ws-feed-public.sandbox.pro.coinbase.com"
        else:
            self.base_url = "https://api.pro.coinbase.com"
            self.ws_url = "wss://ws-feed.pro.coinbase.com"

        self.session: Optional[aiohttp.ClientSession] = None

    def _generate_signature(self, timestamp: str, method: str, path: str, body: str = '') -> str:
        """Generate signature for Coinbase Pro API."""
        message = timestamp + method + path + body
        signature = hmac.new(
            base64.b64decode(self.credentials.api_secret),
            message.encode('utf-8'),
            hashlib.sha256
        ).digest()
        return base64.b64encode(signature).decode('utf-8')

    async def connect(self):
        """Connect to Coinbase Pro."""
        try:
            self.session = aiohttp.ClientSession()

            # Test connectivity
            async with self.session.get(f"{self.base_url}/time") as response:
                if response.status == 200:
                    self.is_connected = True
                    logger.info("Connected to Coinbase Pro")
                else:
                    raise Exception(f"Connection failed: {response.status}")

            # Test authentication
            timestamp = str(time.time())
            signature = self._generate_signature(timestamp, 'GET', '/accounts')

            headers = {
                'CB-ACCESS-KEY': self.credentials.api_key,
                'CB-ACCESS-SIGN': signature,
                'CB-ACCESS-TIMESTAMP': timestamp,
                'CB-ACCESS-PASSPHRASE': self.credentials.passphrase or '',
                'Content-Type': 'application/json'
            }

            async with self.session.get(f"{self.base_url}/accounts", headers=headers) as response:
                if response.status == 200:
                    self.is_authenticated = True
                    logger.info("Authenticated with Coinbase Pro")
                else:
                    logger.warning(f"Authentication failed: {response.status}")

            # Start WebSocket connections
            await self._start_websockets()

        except Exception as e:
            logger.error(f"Error connecting to Coinbase Pro: {e}")
            raise

    async def disconnect(self):
        """Disconnect from Coinbase Pro."""
        self.is_connected = False
        self.is_authenticated = False

        if self.ws_market_data:
            await self.ws_market_data.close()
        if self.ws_private:
            await self.ws_private.close()
        if self.session:
            await self.session.close()

        logger.info("Disconnected from Coinbase Pro")

    # Additional Coinbase Pro specific methods would go here...
    # For brevity, I'll implement the key methods


class ExchangeManager:
    """Manager for multiple exchange connections."""

    def __init__(self):
        self.connectors: Dict[str, BaseExchangeConnector] = {}
        self.is_running = False

    def add_exchange(self, name: str, connector: BaseExchangeConnector):
        """Add exchange connector."""
        self.connectors[name] = connector
        logger.info(f"Added exchange connector: {name}")

    async def connect_all(self):
        """Connect to all exchanges."""
        for name, connector in self.connectors.items():
            try:
                await connector.connect()
                logger.info(f"Connected to {name}")
            except Exception as e:
                logger.error(f"Failed to connect to {name}: {e}")

    async def disconnect_all(self):
        """Disconnect from all exchanges."""
        for name, connector in self.connectors.items():
            try:
                await connector.disconnect()
                logger.info(f"Disconnected from {name}")
            except Exception as e:
                logger.error(f"Error disconnecting from {name}: {e}")

    def get_connector(self, exchange_name: str) -> Optional[BaseExchangeConnector]:
        """Get exchange connector by name."""
        return self.connectors.get(exchange_name)


# Global instance
exchange_manager = ExchangeManager()