"""
WebSocket connection manager for handling client connections.
"""
import json
import asyncio
from typing import Dict, List, Set, Any, Optional
from fastapi import WebSocket, WebSocketDisconnect
from datetime import datetime

from app.core.logging import LoggerMixin


class ConnectionManager(LoggerMixin):
    """Manages WebSocket connections for real-time communication."""

    def __init__(self):
        # Active connections: {user_id: {connection_id: websocket}}
        self.active_connections: Dict[int, Dict[str, WebSocket]] = {}

        # Subscriptions: {user_id: {symbol: set of connection_ids}}
        self.subscriptions: Dict[int, Dict[str, Set[str]]] = {}

        # Connection metadata: {connection_id: metadata}
        self.connection_metadata: Dict[str, Dict[str, Any]] = {}

    async def connect(self, websocket: WebSocket, user: Dict[str, Any], connection_id: str) -> None:
        """Accept a new WebSocket connection."""
        await websocket.accept()

        user_id = user["id"]
        username = user["username"]

        # Initialize user connections if not exists
        if user_id not in self.active_connections:
            self.active_connections[user_id] = {}
            self.subscriptions[user_id] = {}

        # Store connection
        self.active_connections[user_id][connection_id] = websocket
        self.connection_metadata[connection_id] = {
            "user_id": user_id,
            "username": username,
            "connected_at": datetime.now(),
            "last_ping": datetime.now()
        }

        self.logger.info(
            f"WebSocket connection established",
            user_id=user_id,
            connection_id=connection_id,
            total_connections=self.get_total_connections()
        )

        # Send welcome message
        await self.send_personal_message({
            "type": "connection_established",
            "data": {
                "connection_id": connection_id,
                "user_id": user["id"],
                "timestamp": datetime.now().isoformat()
            }
        }, user["id"], connection_id)

    def disconnect(self, user_id: int, connection_id: str) -> None:
        """Remove a WebSocket connection."""
        try:
            # Remove from active connections
            if user_id in self.active_connections:
                if connection_id in self.active_connections[user_id]:
                    del self.active_connections[user_id][connection_id]

                # Clean up empty user entry
                if not self.active_connections[user_id]:
                    del self.active_connections[user_id]

            # Remove from subscriptions
            if user_id in self.subscriptions:
                for symbol in list(self.subscriptions[user_id].keys()):
                    if connection_id in self.subscriptions[user_id][symbol]:
                        self.subscriptions[user_id][symbol].discard(connection_id)

                    # Clean up empty symbol subscriptions
                    if not self.subscriptions[user_id][symbol]:
                        del self.subscriptions[user_id][symbol]

                # Clean up empty user subscriptions
                if not self.subscriptions[user_id]:
                    del self.subscriptions[user_id]

            # Remove connection metadata
            if connection_id in self.connection_metadata:
                del self.connection_metadata[connection_id]

            self.logger.info(
                f"WebSocket connection disconnected",
                user_id=user_id,
                connection_id=connection_id,
                total_connections=self.get_total_connections()
            )

        except Exception as e:
            self.logger.error(f"Error during disconnect: {str(e)}")

    async def send_personal_message(
        self,
        message: Dict[str, Any],
        user_id: int,
        connection_id: Optional[str] = None
    ) -> None:
        """Send message to a specific user or connection."""
        if user_id not in self.active_connections:
            return

        connections_to_send = []
        if connection_id:
            # Send to specific connection
            if connection_id in self.active_connections[user_id]:
                connections_to_send.append(self.active_connections[user_id][connection_id])
        else:
            # Send to all user connections
            connections_to_send = list(self.active_connections[user_id].values())

        # Send message to all target connections
        for websocket in connections_to_send:
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                self.logger.error(f"Failed to send message to user {user_id}: {str(e)}")

    async def broadcast_to_subscribers(self, symbol: str, message: Dict[str, Any]) -> None:
        """Broadcast message to all subscribers of a symbol."""
        sent_count = 0

        for user_id, user_subscriptions in self.subscriptions.items():
            if symbol in user_subscriptions:
                for connection_id in user_subscriptions[symbol]:
                    if (user_id in self.active_connections and
                        connection_id in self.active_connections[user_id]):

                        try:
                            websocket = self.active_connections[user_id][connection_id]
                            await websocket.send_text(json.dumps(message))
                            sent_count += 1
                        except Exception as e:
                            self.logger.error(
                                f"Failed to send broadcast to user {user_id}, connection {connection_id}: {str(e)}"
                            )

        if sent_count > 0:
            self.logger.debug(f"Broadcasted {symbol} data to {sent_count} connections")

    async def subscribe_to_symbol(self, user_id: int, connection_id: str, symbol: str) -> None:
        """Subscribe a connection to symbol updates."""
        if user_id not in self.subscriptions:
            self.subscriptions[user_id] = {}

        if symbol not in self.subscriptions[user_id]:
            self.subscriptions[user_id][symbol] = set()

        self.subscriptions[user_id][symbol].add(connection_id)

        self.logger.info(
            f"Subscribed to symbol",
            user_id=user_id,
            connection_id=connection_id,
            symbol=symbol
        )

    async def unsubscribe_from_symbol(self, user_id: int, connection_id: str, symbol: str) -> None:
        """Unsubscribe a connection from symbol updates."""
        if (user_id in self.subscriptions and
            symbol in self.subscriptions[user_id] and
            connection_id in self.subscriptions[user_id][symbol]):

            self.subscriptions[user_id][symbol].discard(connection_id)

            # Clean up empty subscriptions
            if not self.subscriptions[user_id][symbol]:
                del self.subscriptions[user_id][symbol]

            self.logger.info(
                f"Unsubscribed from symbol",
                user_id=user_id,
                connection_id=connection_id,
                symbol=symbol
            )

    def get_user_subscriptions(self, user_id: int) -> List[str]:
        """Get all symbols a user is subscribed to."""
        if user_id in self.subscriptions:
            return list(self.subscriptions[user_id].keys())
        return []

    def get_symbol_subscribers(self, symbol: str) -> int:
        """Get count of subscribers for a symbol."""
        count = 0
        for user_subscriptions in self.subscriptions.values():
            if symbol in user_subscriptions:
                count += len(user_subscriptions[symbol])
        return count

    def get_total_connections(self) -> int:
        """Get total number of active connections."""
        total = 0
        for user_connections in self.active_connections.values():
            total += len(user_connections)
        return total

    def get_connection_stats(self) -> Dict[str, Any]:
        """Get connection statistics."""
        return {
            "total_connections": self.get_total_connections(),
            "total_users": len(self.active_connections),
            "total_subscriptions": sum(
                len(user_subs) for user_subs in self.subscriptions.values()
            ),
            "unique_symbols": len(set(
                symbol for user_subs in self.subscriptions.values()
                for symbol in user_subs.keys()
            ))
        }


# Global connection manager instance
connection_manager = ConnectionManager()