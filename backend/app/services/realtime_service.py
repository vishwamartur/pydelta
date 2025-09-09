"""
Real-time data service for coordinating market data flow.
"""
import asyncio
import json
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.core.logging import LoggerMixin
from app.core.database import SessionLocal
from app.services.market_data_service import MarketDataService
from app.websocket.connection_manager import connection_manager
from app.websocket.delta_ws_client import delta_ws_client


class RealtimeDataService(LoggerMixin):
    """Service for managing real-time market data flow."""

    def __init__(self):
        self.active_symbols: set = set()
        self.last_ticker_update: Dict[str, datetime] = {}
        self.last_orderbook_update: Dict[str, datetime] = {}
        self.ticker_cache: Dict[str, Dict[str, Any]] = {}
        self.orderbook_cache: Dict[str, Dict[str, Any]] = {}
        
        # Data aggregation settings
        self.ticker_update_interval = 1.0  # seconds
        self.orderbook_update_interval = 0.5  # seconds
        self.trade_buffer_size = 100
        
        # Background tasks
        self.background_tasks: List[asyncio.Task] = []

    async def start(self) -> None:
        """Start the real-time data service."""
        self.logger.info("Starting real-time data service")
        
        # Start background tasks
        self.background_tasks.append(
            asyncio.create_task(self._periodic_health_check())
        )
        self.background_tasks.append(
            asyncio.create_task(self._periodic_data_cleanup())
        )
        
        self.logger.info("Real-time data service started")

    async def stop(self) -> None:
        """Stop the real-time data service."""
        self.logger.info("Stopping real-time data service")
        
        # Cancel background tasks
        for task in self.background_tasks:
            task.cancel()
            
        # Wait for tasks to complete
        await asyncio.gather(*self.background_tasks, return_exceptions=True)
        self.background_tasks.clear()
        
        self.logger.info("Real-time data service stopped")

    async def subscribe_to_symbol(self, symbol: str) -> bool:
        """Subscribe to real-time data for a symbol."""
        try:
            if symbol not in self.active_symbols:
                # Connect to Delta Exchange if not connected
                if not delta_ws_client.is_connected:
                    await delta_ws_client.connect()
                
                # Subscribe to all data types
                success = await asyncio.gather(
                    delta_ws_client.subscribe_to_ticker(symbol),
                    delta_ws_client.subscribe_to_orderbook(symbol),
                    delta_ws_client.subscribe_to_trades(symbol),
                    return_exceptions=True
                )
                
                if all(success):
                    self.active_symbols.add(symbol)
                    self.logger.info(f"Successfully subscribed to real-time data for {symbol}")
                    
                    # Send initial data to new subscribers
                    await self._send_initial_data(symbol)
                    return True
                else:
                    self.logger.error(f"Failed to subscribe to some data types for {symbol}")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error subscribing to symbol {symbol}: {str(e)}")
            return False

    async def unsubscribe_from_symbol(self, symbol: str) -> bool:
        """Unsubscribe from real-time data for a symbol."""
        try:
            if symbol in self.active_symbols:
                # Check if there are still subscribers
                if connection_manager.get_symbol_subscribers(symbol) == 0:
                    # Unsubscribe from Delta Exchange
                    await asyncio.gather(
                        delta_ws_client.unsubscribe_from_ticker(symbol),
                        delta_ws_client.unsubscribe_from_orderbook(symbol),
                        delta_ws_client.unsubscribe_from_trades(symbol),
                        return_exceptions=True
                    )
                    
                    self.active_symbols.discard(symbol)
                    
                    # Clean up cached data
                    self.ticker_cache.pop(symbol, None)
                    self.orderbook_cache.pop(symbol, None)
                    self.last_ticker_update.pop(symbol, None)
                    self.last_orderbook_update.pop(symbol, None)
                    
                    self.logger.info(f"Unsubscribed from real-time data for {symbol}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error unsubscribing from symbol {symbol}: {str(e)}")
            return False

    async def _send_initial_data(self, symbol: str) -> None:
        """Send initial market data for a symbol to new subscribers."""
        try:
            db = SessionLocal()
            try:
                market_service = MarketDataService(db)
                
                # Get initial ticker data
                ticker_data = await market_service.get_ticker(symbol)
                if ticker_data:
                    message = {
                        "type": "ticker_update",
                        "data": {
                            "symbol": symbol,
                            "price": ticker_data.get("close"),
                            "change_24h": ticker_data.get("change_24h"),
                            "volume": ticker_data.get("volume"),
                            "high": ticker_data.get("high"),
                            "low": ticker_data.get("low"),
                            "timestamp": datetime.now().isoformat()
                        }
                    }
                    await connection_manager.broadcast_to_subscribers(symbol, message)
                
                # Get initial orderbook data
                orderbook_data = await market_service.get_orderbook(symbol, depth=20)
                if orderbook_data:
                    message = {
                        "type": "orderbook_update",
                        "data": {
                            "symbol": symbol,
                            "bids": orderbook_data.get("buy", []),
                            "asks": orderbook_data.get("sell", []),
                            "timestamp": datetime.now().isoformat()
                        }
                    }
                    await connection_manager.broadcast_to_subscribers(symbol, message)
                    
            finally:
                db.close()
                
        except Exception as e:
            self.logger.error(f"Error sending initial data for {symbol}: {str(e)}")

    async def process_ticker_update(self, symbol: str, data: Dict[str, Any]) -> None:
        """Process and potentially throttle ticker updates."""
        try:
            now = datetime.now()
            last_update = self.last_ticker_update.get(symbol)
            
            # Throttle updates to prevent spam
            if (last_update and 
                (now - last_update).total_seconds() < self.ticker_update_interval):
                # Cache the update but don't broadcast yet
                self.ticker_cache[symbol] = data
                return
            
            # Update timestamp and broadcast
            self.last_ticker_update[symbol] = now
            
            # Use cached data if available (more recent)
            broadcast_data = self.ticker_cache.get(symbol, data)
            self.ticker_cache.pop(symbol, None)
            
            message = {
                "type": "ticker_update",
                "data": broadcast_data
            }
            
            await connection_manager.broadcast_to_subscribers(symbol, message)
            
        except Exception as e:
            self.logger.error(f"Error processing ticker update for {symbol}: {str(e)}")

    async def process_orderbook_update(self, symbol: str, data: Dict[str, Any]) -> None:
        """Process and potentially throttle orderbook updates."""
        try:
            now = datetime.now()
            last_update = self.last_orderbook_update.get(symbol)
            
            # Throttle updates
            if (last_update and 
                (now - last_update).total_seconds() < self.orderbook_update_interval):
                # Cache the update
                self.orderbook_cache[symbol] = data
                return
            
            # Update timestamp and broadcast
            self.last_orderbook_update[symbol] = now
            
            # Use cached data if available
            broadcast_data = self.orderbook_cache.get(symbol, data)
            self.orderbook_cache.pop(symbol, None)
            
            message = {
                "type": "orderbook_update",
                "data": broadcast_data
            }
            
            await connection_manager.broadcast_to_subscribers(symbol, message)
            
        except Exception as e:
            self.logger.error(f"Error processing orderbook update for {symbol}: {str(e)}")

    async def process_trade_update(self, symbol: str, data: Dict[str, Any]) -> None:
        """Process trade updates (no throttling needed)."""
        try:
            message = {
                "type": "trade_update",
                "data": data
            }
            
            await connection_manager.broadcast_to_subscribers(symbol, message)
            
        except Exception as e:
            self.logger.error(f"Error processing trade update for {symbol}: {str(e)}")

    async def _periodic_health_check(self) -> None:
        """Periodic health check for WebSocket connections."""
        while True:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                # Check Delta Exchange connection
                if self.active_symbols and not delta_ws_client.is_connected:
                    self.logger.warning("Delta Exchange WebSocket disconnected, attempting reconnection")
                    await delta_ws_client.connect()
                
                # Log connection stats
                stats = connection_manager.get_connection_stats()
                self.logger.debug(f"Connection stats: {stats}")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in health check: {str(e)}")

    async def _periodic_data_cleanup(self) -> None:
        """Periodic cleanup of old cached data."""
        while True:
            try:
                await asyncio.sleep(300)  # Cleanup every 5 minutes
                
                now = datetime.now()
                cutoff = now - timedelta(minutes=10)
                
                # Clean up old ticker updates
                expired_tickers = [
                    symbol for symbol, timestamp in self.last_ticker_update.items()
                    if timestamp < cutoff
                ]
                for symbol in expired_tickers:
                    self.last_ticker_update.pop(symbol, None)
                    self.ticker_cache.pop(symbol, None)
                
                # Clean up old orderbook updates
                expired_orderbooks = [
                    symbol for symbol, timestamp in self.last_orderbook_update.items()
                    if timestamp < cutoff
                ]
                for symbol in expired_orderbooks:
                    self.last_orderbook_update.pop(symbol, None)
                    self.orderbook_cache.pop(symbol, None)
                
                if expired_tickers or expired_orderbooks:
                    self.logger.debug(f"Cleaned up {len(expired_tickers)} ticker and {len(expired_orderbooks)} orderbook cache entries")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in data cleanup: {str(e)}")

    def get_active_symbols(self) -> List[str]:
        """Get list of currently active symbols."""
        return list(self.active_symbols)

    def get_stats(self) -> Dict[str, Any]:
        """Get real-time service statistics."""
        return {
            "active_symbols": len(self.active_symbols),
            "symbols": list(self.active_symbols),
            "ticker_cache_size": len(self.ticker_cache),
            "orderbook_cache_size": len(self.orderbook_cache),
            "delta_ws_connected": delta_ws_client.is_connected,
            "background_tasks": len(self.background_tasks)
        }


# Global real-time service instance
realtime_service = RealtimeDataService()
