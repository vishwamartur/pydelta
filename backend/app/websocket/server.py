"""
WebSocket server endpoints for real-time communication.
"""
import json
import uuid
from typing import Dict, Any
from fastapi import WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.routing import APIRouter

from app.core.logging import LoggerMixin
from app.services.env_auth_service import get_current_user
from app.websocket.connection_manager import connection_manager
from app.websocket.handlers import message_handler


router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time communication."""
    connection_id = str(uuid.uuid4())
    user = None

    try:
        # Create a default user for demo mode (no authentication required)
        user = {
            "id": 1,
            "username": "demo_user",
            "email": "demo@hft.local",
            "is_active": True
        }

        # Accept connection
        await connection_manager.connect(websocket, user, connection_id)

        # Handle messages
        while True:
            try:
                # Receive message
                data = await websocket.receive_text()
                message = json.loads(data)

                # Handle message
                await message_handler.handle_message(message, user, connection_id)

            except json.JSONDecodeError:
                await connection_manager.send_personal_message(
                    {
                        "type": "error",
                        "data": {
                            "message": "Invalid JSON format",
                            "timestamp": "now"
                        }
                    },
                    user["id"],
                    connection_id
                )

    except WebSocketDisconnect:
        print(f"WebSocket disconnected: {connection_id}")

    except Exception as e:
        print(f"WebSocket error: {str(e)}")

    finally:
        # Clean up connection
        if user:
            connection_manager.disconnect(user["id"], connection_id)


class WebSocketServer(LoggerMixin):
    """WebSocket server for handling client connections."""

    @router.get("/ws/stats")
    async def get_websocket_stats(
        self,
        current_user: Dict[str, Any] = Depends(get_current_user)
    ) -> Dict[str, Any]:
        """Get WebSocket connection statistics."""
        return connection_manager.get_connection_stats()


# Create server instance
websocket_server = WebSocketServer()