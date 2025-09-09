"""
WebSocket message handlers for client requests.
"""
import json
from typing import Dict, Any
from datetime import datetime

from app.core.logging import LoggerMixin
from app.services.env_auth_service import get_current_user
from app.websocket.connection_manager import connection_manager
from app.websocket.delta_ws_client import delta_ws_client


class WebSocketMessageHandler(LoggerMixin):
    """Handler for WebSocket messages from clients."""

    def __init__(self):
        self.handlers = {
            "ping": self._handle_ping,
            "subscribe": self._handle_subscribe,
            "unsubscribe": self._handle_unsubscribe,
            "get_subscriptions": self._handle_get_subscriptions,
            "get_ticker": self._handle_get_ticker,
            "get_orderbook": self._handle_get_orderbook,
        }

    async def handle_message(
        self,
        message: Dict[str, Any],
        user: Dict[str, Any],
        connection_id: str
    ) -> None:
        """Handle incoming WebSocket message."""
        try:
            message_type = message.get("type")

            if message_type in self.handlers:
                await self.handlers[message_type](message, user, connection_id)
            else:
                await self._send_error(
                    user["id"],
                    connection_id,
                    f"Unknown message type: {message_type}"
                )

        except Exception as e:
            self.logger.error(f"Error handling WebSocket message: {str(e)}")
            await self._send_error(user["id"], connection_id, "Internal server error")

    async def _handle_ping(
        self,
        message: Dict[str, Any],
        user: Dict[str, Any],
        connection_id: str
    ) -> None:
        """Handle ping message."""
        await connection_manager.send_personal_message(
            {
                "type": "pong",
                "data": {
                    "timestamp": datetime.now().isoformat()
                }
            },
            user["id"],
            connection_id
        )

    async def _handle_subscribe(
        self,
        message: Dict[str, Any],
        user: Dict[str, Any],
        connection_id: str
    ) -> None:
        """Handle subscription request."""
        try:
            data = message.get("data", {})
            symbol = data.get("symbol")

            if not symbol:
                await self._send_error(user["id"], connection_id, "Symbol is required")
                return

            # Subscribe user to symbol updates
            await connection_manager.subscribe_to_symbol(user["id"], connection_id, symbol)

            # Subscribe to real-time data through the service
            from app.services.realtime_service import realtime_service
            await realtime_service.subscribe_to_symbol(symbol)

            # Send confirmation
            await connection_manager.send_personal_message(
                {
                    "type": "subscription_confirmed",
                    "data": {
                        "symbol": symbol,
                        "timestamp": datetime.now().isoformat()
                    }
                },
                user["id"],
                connection_id
            )

        except Exception as e:
            self.logger.error(f"Error handling subscribe: {str(e)}")
            await self._send_error(user["id"], connection_id, "Failed to subscribe")

    async def _handle_unsubscribe(
        self,
        message: Dict[str, Any],
        user: Dict[str, Any],
        connection_id: str
    ) -> None:
        """Handle unsubscription request."""
        try:
            data = message.get("data", {})
            symbol = data.get("symbol")

            if not symbol:
                await self._send_error(user["id"], connection_id, "Symbol is required")
                return

            # Unsubscribe user from symbol updates
            await connection_manager.unsubscribe_from_symbol(user["id"], connection_id, symbol)

            # Unsubscribe from real-time data through the service
            from app.services.realtime_service import realtime_service
            await realtime_service.unsubscribe_from_symbol(symbol)

            # Send confirmation
            await connection_manager.send_personal_message(
                {
                    "type": "unsubscription_confirmed",
                    "data": {
                        "symbol": symbol,
                        "timestamp": datetime.now().isoformat()
                    }
                },
                user["id"],
                connection_id
            )

        except Exception as e:
            self.logger.error(f"Error handling unsubscribe: {str(e)}")
            await self._send_error(user["id"], connection_id, "Failed to unsubscribe")

    async def _handle_get_subscriptions(
        self,
        message: Dict[str, Any],
        user: Dict[str, Any],
        connection_id: str
    ) -> None:
        """Handle get subscriptions request."""
        try:
            subscriptions = connection_manager.get_user_subscriptions(user["id"])

            await connection_manager.send_personal_message(
                {
                    "type": "subscriptions_list",
                    "data": {
                        "subscriptions": subscriptions,
                        "timestamp": datetime.now().isoformat()
                    }
                },
                user["id"],
                connection_id
            )

        except Exception as e:
            self.logger.error(f"Error getting subscriptions: {str(e)}")
            await self._send_error(user["id"], connection_id, "Failed to get subscriptions")

    async def _handle_get_ticker(
        self,
        message: Dict[str, Any],
        user: Dict[str, Any],
        connection_id: str
    ) -> None:
        """Handle get ticker request."""
        try:
            from app.services.market_data_service import MarketDataService
            from app.core.database import SessionLocal

            data = message.get("data", {})
            symbol = data.get("symbol")

            if not symbol:
                await self._send_error(user["id"], connection_id, "Symbol is required")
                return

            # Get ticker data
            db = SessionLocal()
            try:
                market_service = MarketDataService(db)
                ticker = await market_service.get_ticker(symbol)

                await connection_manager.send_personal_message(
                    {
                        "type": "ticker_data",
                        "data": {
                            "symbol": symbol,
                            "ticker": ticker,
                            "timestamp": datetime.now().isoformat()
                        }
                    },
                    user["id"],
                    connection_id
                )

            finally:
                db.close()

        except Exception as e:
            self.logger.error(f"Error getting ticker: {str(e)}")
            await self._send_error(user["id"], connection_id, "Failed to get ticker")

    async def _handle_get_orderbook(
        self,
        message: Dict[str, Any],
        user: Dict[str, Any],
        connection_id: str
    ) -> None:
        """Handle get orderbook request."""
        try:
            from app.services.market_data_service import MarketDataService
            from app.core.database import SessionLocal

            data = message.get("data", {})
            symbol = data.get("symbol")
            depth = data.get("depth", 20)

            if not symbol:
                await self._send_error(user["id"], connection_id, "Symbol is required")
                return

            # Get orderbook data
            db = SessionLocal()
            try:
                market_service = MarketDataService(db)
                orderbook = await market_service.get_orderbook(symbol, depth)

                await connection_manager.send_personal_message(
                    {
                        "type": "orderbook_data",
                        "data": {
                            "symbol": symbol,
                            "orderbook": orderbook,
                            "timestamp": datetime.now().isoformat()
                        }
                    },
                    user["id"],
                    connection_id
                )

            finally:
                db.close()

        except Exception as e:
            self.logger.error(f"Error getting orderbook: {str(e)}")
            await self._send_error(user["id"], connection_id, "Failed to get orderbook")

    async def _send_error(self, user_id: int, connection_id: str, error_message: str) -> None:
        """Send error message to client."""
        await connection_manager.send_personal_message(
            {
                "type": "error",
                "data": {
                    "message": error_message,
                    "timestamp": datetime.now().isoformat()
                }
            },
            user_id,
            connection_id
        )


# Global message handler instance
message_handler = WebSocketMessageHandler()