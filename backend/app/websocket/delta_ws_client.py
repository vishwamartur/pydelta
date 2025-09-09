"""
Delta Exchange WebSocket client for real-time market data.
"""
import json
import asyncio
import websockets
from typing import Dict, Any, Set, Callable, Optional
from datetime import datetime
import time

from app.core.config import settings
from app.core.logging import LoggerMixin
from app.websocket.connection_manager import connection_manager


class DeltaWebSocketClient(LoggerMixin):
    """WebSocket client for Delta Exchange real-time data."""

    def __init__(self):
        self.ws_url = settings.DELTA_WS_URL
        self.websocket = None
        self.is_connected = False
        self.subscribed_symbols: Set[str] = set()
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = settings.WS_RECONNECT_ATTEMPTS
        self.reconnect_delay = settings.WS_RECONNECT_DELAY
        self.heartbeat_interval = settings.WS_HEARTBEAT_INTERVAL
        self.last_heartbeat = None

        # Message handlers
        self.message_handlers: Dict[str, Callable] = {
            "ticker": self._handle_ticker_update,
            "orderbook": self._handle_orderbook_update,
            "trade": self._handle_trade_update,
            "pong": self._handle_pong,
        }

    async def connect(self) -> bool:
        """Connect to Delta Exchange WebSocket."""
        try:
            self.logger.info(f"Connecting to Delta Exchange WebSocket: {self.ws_url}")

            self.websocket = await websockets.connect(
                self.ws_url,
                ping_interval=self.heartbeat_interval,
                ping_timeout=10,
                close_timeout=10
            )

            self.is_connected = True
            self.reconnect_attempts = 0
            self.last_heartbeat = time.time()

            self.logger.info("Connected to Delta Exchange WebSocket")

            # Start message handling
            asyncio.create_task(self._message_handler())
            asyncio.create_task(self._heartbeat_monitor())

            return True

        except Exception as e:
            self.logger.error(f"Failed to connect to Delta Exchange WebSocket: {str(e)}")
            self.is_connected = False
            return False

    async def disconnect(self) -> None:
        """Disconnect from Delta Exchange WebSocket."""
        self.is_connected = False

        if self.websocket:
            try:
                await self.websocket.close()
                self.logger.info("Disconnected from Delta Exchange WebSocket")
            except Exception as e:
                self.logger.error(f"Error during disconnect: {str(e)}")

        self.websocket = None
        self.subscribed_symbols.clear()

    async def subscribe_to_ticker(self, symbol: str) -> bool:
        """Subscribe to ticker updates for a symbol."""
        if not self.is_connected:
            self.logger.warning("Cannot subscribe: not connected to WebSocket")
            return False

        try:
            message = {
                "type": "subscribe",
                "payload": {
                    "channels": [
                        {
                            "name": "v2/ticker",
                            "symbols": [symbol]
                        }
                    ]
                }
            }

            await self.websocket.send(json.dumps(message))
            self.subscribed_symbols.add(symbol)

            self.logger.info(f"Subscribed to ticker updates for {symbol}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to subscribe to ticker for {symbol}: {str(e)}")
            return False

    async def unsubscribe_from_ticker(self, symbol: str) -> bool:
        """Unsubscribe from ticker updates for a symbol."""
        if not self.is_connected:
            return False

        try:
            message = {
                "type": "unsubscribe",
                "payload": {
                    "channels": [
                        {
                            "name": "v2/ticker",
                            "symbols": [symbol]
                        }
                    ]
                }
            }

            await self.websocket.send(json.dumps(message))
            self.subscribed_symbols.discard(symbol)

            self.logger.info(f"Unsubscribed from ticker updates for {symbol}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to unsubscribe from ticker for {symbol}: {str(e)}")
            return False

    async def subscribe_to_orderbook(self, symbol: str) -> bool:
        """Subscribe to orderbook updates for a symbol."""
        if not self.is_connected:
            return False

        try:
            message = {
                "type": "subscribe",
                "payload": {
                    "channels": [
                        {
                            "name": "v2/orderbook",
                            "symbols": [symbol]
                        }
                    ]
                }
            }

            await self.websocket.send(json.dumps(message))

            self.logger.info(f"Subscribed to orderbook updates for {symbol}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to subscribe to orderbook for {symbol}: {str(e)}")
            return False

    async def unsubscribe_from_orderbook(self, symbol: str) -> bool:
        """Unsubscribe from orderbook updates for a symbol."""
        if not self.is_connected:
            return False

        try:
            message = {
                "type": "unsubscribe",
                "payload": {
                    "channels": [
                        {
                            "name": "v2/orderbook",
                            "symbols": [symbol]
                        }
                    ]
                }
            }

            await self.websocket.send(json.dumps(message))

            self.logger.info(f"Unsubscribed from orderbook updates for {symbol}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to unsubscribe from orderbook for {symbol}: {str(e)}")
            return False

    async def subscribe_to_trades(self, symbol: str) -> bool:
        """Subscribe to trade updates for a symbol."""
        if not self.is_connected:
            return False

        try:
            message = {
                "type": "subscribe",
                "payload": {
                    "channels": [
                        {
                            "name": "v2/trades",
                            "symbols": [symbol]
                        }
                    ]
                }
            }

            await self.websocket.send(json.dumps(message))

            self.logger.info(f"Subscribed to trade updates for {symbol}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to subscribe to trades for {symbol}: {str(e)}")
            return False

    async def unsubscribe_from_trades(self, symbol: str) -> bool:
        """Unsubscribe from trade updates for a symbol."""
        if not self.is_connected:
            return False

        try:
            message = {
                "type": "unsubscribe",
                "payload": {
                    "channels": [
                        {
                            "name": "v2/trades",
                            "symbols": [symbol]
                        }
                    ]
                }
            }

            await self.websocket.send(json.dumps(message))

            self.logger.info(f"Unsubscribed from trade updates for {symbol}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to unsubscribe from trades for {symbol}: {str(e)}")
            return False

    async def _message_handler(self) -> None:
        """Handle incoming WebSocket messages."""
        try:
            async for message in self.websocket:
                try:
                    data = json.loads(message)
                    await self._process_message(data)

                except json.JSONDecodeError as e:
                    self.logger.error(f"Failed to decode WebSocket message: {str(e)}")
                except Exception as e:
                    self.logger.error(f"Error processing WebSocket message: {str(e)}")

        except websockets.exceptions.ConnectionClosed:
            self.logger.warning("WebSocket connection closed")
            self.is_connected = False
            await self._handle_reconnect()

        except Exception as e:
            self.logger.error(f"WebSocket message handler error: {str(e)}")
            self.is_connected = False
            await self._handle_reconnect()

    async def _process_message(self, data: Dict[str, Any]) -> None:
        """Process incoming WebSocket message."""
        message_type = data.get("type")

        if message_type in self.message_handlers:
            await self.message_handlers[message_type](data)
        else:
            self.logger.debug(f"Unhandled message type: {message_type}")

    async def _handle_ticker_update(self, data: Dict[str, Any]) -> None:
        """Handle ticker update message."""
        try:
            payload = data.get("payload", {})
            symbol = payload.get("symbol")

            if symbol:
                # Process through real-time service for throttling
                from app.services.realtime_service import realtime_service

                ticker_data = {
                    "symbol": symbol,
                    "price": payload.get("close"),
                    "change_24h": payload.get("change_24h"),
                    "volume": payload.get("volume"),
                    "high": payload.get("high"),
                    "low": payload.get("low"),
                    "timestamp": datetime.now().isoformat()
                }

                await realtime_service.process_ticker_update(symbol, ticker_data)

        except Exception as e:
            self.logger.error(f"Error handling ticker update: {str(e)}")

    async def _handle_orderbook_update(self, data: Dict[str, Any]) -> None:
        """Handle orderbook update message."""
        try:
            payload = data.get("payload", {})
            symbol = payload.get("symbol")

            if symbol:
                # Process through real-time service for throttling
                from app.services.realtime_service import realtime_service

                orderbook_data = {
                    "symbol": symbol,
                    "bids": payload.get("buy", []),
                    "asks": payload.get("sell", []),
                    "timestamp": datetime.now().isoformat()
                }

                await realtime_service.process_orderbook_update(symbol, orderbook_data)

        except Exception as e:
            self.logger.error(f"Error handling orderbook update: {str(e)}")

    async def _handle_trade_update(self, data: Dict[str, Any]) -> None:
        """Handle trade update message."""
        try:
            payload = data.get("payload", {})
            symbol = payload.get("symbol")

            if symbol:
                # Process through real-time service
                from app.services.realtime_service import realtime_service

                trade_data = {
                    "symbol": symbol,
                    "price": payload.get("price"),
                    "size": payload.get("size"),
                    "side": payload.get("side"),
                    "timestamp": payload.get("timestamp", datetime.now().isoformat())
                }

                await realtime_service.process_trade_update(symbol, trade_data)

        except Exception as e:
            self.logger.error(f"Error handling trade update: {str(e)}")

    async def _handle_pong(self, data: Dict[str, Any]) -> None:
        """Handle pong message."""
        self.last_heartbeat = time.time()

    async def _heartbeat_monitor(self) -> None:
        """Monitor WebSocket connection health."""
        while self.is_connected:
            try:
                await asyncio.sleep(self.heartbeat_interval)

                if self.is_connected and self.websocket:
                    # Send ping
                    await self.websocket.send(json.dumps({"type": "ping"}))

                    # Check if we received pong recently
                    if (self.last_heartbeat and
                        time.time() - self.last_heartbeat > self.heartbeat_interval * 2):
                        self.logger.warning("WebSocket heartbeat timeout")
                        await self._handle_reconnect()
                        break

            except Exception as e:
                self.logger.error(f"Heartbeat monitor error: {str(e)}")
                break

    async def _handle_reconnect(self) -> None:
        """Handle WebSocket reconnection."""
        if self.reconnect_attempts >= self.max_reconnect_attempts:
            self.logger.error("Max reconnection attempts reached")
            return

        self.reconnect_attempts += 1
        self.logger.info(f"Attempting to reconnect ({self.reconnect_attempts}/{self.max_reconnect_attempts})")

        await asyncio.sleep(self.reconnect_delay)

        if await self.connect():
            # Re-subscribe to all symbols
            symbols_to_resubscribe = self.subscribed_symbols.copy()
            self.subscribed_symbols.clear()

            for symbol in symbols_to_resubscribe:
                await self.subscribe_to_ticker(symbol)
                await self.subscribe_to_orderbook(symbol)
                await self.subscribe_to_trades(symbol)


# Global Delta WebSocket client instance
delta_ws_client = DeltaWebSocketClient()