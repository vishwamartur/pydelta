"""
Real-time data API endpoints.
"""
from typing import Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.db.models import User
from app.services.realtime_service import realtime_service
from app.websocket.connection_manager import connection_manager
from app.websocket.delta_ws_client import delta_ws_client

router = APIRouter()


@router.get("/stats")
async def get_realtime_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """Get real-time service statistics."""
    try:
        # Get real-time service stats
        rt_stats = realtime_service.get_stats()
        
        # Get connection manager stats
        conn_stats = connection_manager.get_connection_stats()
        
        # Get Delta WebSocket client stats
        delta_stats = {
            "connected": delta_ws_client.is_connected,
            "subscribed_symbols": len(delta_ws_client.subscribed_symbols),
            "symbols": list(delta_ws_client.subscribed_symbols),
            "reconnect_attempts": delta_ws_client.reconnect_attempts,
            "max_reconnect_attempts": delta_ws_client.max_reconnect_attempts,
            "last_heartbeat": delta_ws_client.last_heartbeat
        }
        
        return {
            "realtime_service": rt_stats,
            "connection_manager": conn_stats,
            "delta_websocket": delta_stats,
            "timestamp": "now"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get real-time stats: {str(e)}"
        )


@router.get("/active-symbols")
async def get_active_symbols(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, List[str]]:
    """Get list of currently active symbols."""
    try:
        active_symbols = realtime_service.get_active_symbols()
        
        return {
            "symbols": active_symbols,
            "count": len(active_symbols)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get active symbols: {str(e)}"
        )


@router.get("/connections")
async def get_connection_info(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """Get detailed connection information."""
    try:
        # Get user's connections
        user_connections = connection_manager.active_connections.get(current_user.id, {})
        user_subscriptions = connection_manager.subscriptions.get(current_user.id, {})
        
        # Get connection metadata for user's connections
        user_connection_details = []
        for conn_id, websocket in user_connections.items():
            metadata = connection_manager.connection_metadata.get(conn_id, {})
            user_connection_details.append({
                "connection_id": conn_id,
                "connected_at": metadata.get("connected_at"),
                "last_ping": metadata.get("last_ping"),
                "subscriptions": list(user_subscriptions.keys())
            })
        
        return {
            "user_id": current_user.id,
            "username": current_user.username,
            "active_connections": len(user_connections),
            "total_subscriptions": len(user_subscriptions),
            "connections": user_connection_details,
            "subscribed_symbols": list(user_subscriptions.keys())
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get connection info: {str(e)}"
        )


@router.post("/reconnect-delta")
async def reconnect_delta_websocket(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Force reconnection to Delta Exchange WebSocket."""
    try:
        # Disconnect first
        await delta_ws_client.disconnect()
        
        # Reconnect
        success = await delta_ws_client.connect()
        
        if success:
            return {"message": "Successfully reconnected to Delta Exchange WebSocket"}
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to reconnect to Delta Exchange WebSocket"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reconnect: {str(e)}"
        )


@router.get("/health")
async def get_realtime_health(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """Get real-time system health status."""
    try:
        # Check various components
        health_status = {
            "overall": "healthy",
            "components": {
                "realtime_service": {
                    "status": "healthy",
                    "active_symbols": len(realtime_service.get_active_symbols()),
                    "background_tasks": len(realtime_service.background_tasks)
                },
                "delta_websocket": {
                    "status": "healthy" if delta_ws_client.is_connected else "unhealthy",
                    "connected": delta_ws_client.is_connected,
                    "subscriptions": len(delta_ws_client.subscribed_symbols)
                },
                "connection_manager": {
                    "status": "healthy",
                    "total_connections": connection_manager.get_total_connections(),
                    "total_users": len(connection_manager.active_connections)
                }
            }
        }
        
        # Determine overall health
        unhealthy_components = [
            name for name, component in health_status["components"].items()
            if component["status"] != "healthy"
        ]
        
        if unhealthy_components:
            health_status["overall"] = "degraded"
            health_status["issues"] = unhealthy_components
        
        return health_status
        
    except Exception as e:
        return {
            "overall": "unhealthy",
            "error": str(e),
            "components": {}
        }


@router.post("/force-symbol-refresh/{symbol}")
async def force_symbol_refresh(
    symbol: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Force refresh of data for a specific symbol."""
    try:
        # Send initial data for the symbol
        await realtime_service._send_initial_data(symbol)
        
        return {
            "message": f"Successfully refreshed data for {symbol}",
            "symbol": symbol
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to refresh symbol data: {str(e)}"
        )
