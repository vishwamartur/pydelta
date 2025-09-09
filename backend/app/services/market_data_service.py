"""
Market data service for fetching and caching market information.
"""
from typing import Dict, Any, List, Optional
from decimal import Decimal
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import asyncio

from app.core.logging import LoggerMixin
from app.core.exceptions import ExternalAPIException
from app.db.models import MarketData
from app.services.delta_client import DeltaExchangeClient


class MarketDataService(LoggerMixin):
    """Service for market data operations."""

    def __init__(self, db: Session):
        self.db = db
        self._cache = {}
        self._cache_ttl = 60  # Cache TTL in seconds

    async def get_ticker(self, symbol: str, use_cache: bool = True) -> Dict[str, Any]:
        """Get ticker data for a symbol."""
        cache_key = f"ticker_{symbol}"

        # Check cache first
        if use_cache and self._is_cache_valid(cache_key):
            return self._cache[cache_key]["data"]

        try:
            async with DeltaExchangeClient() as client:
                ticker = await client.get_ticker(symbol)

                # Cache the result
                self._cache[cache_key] = {
                    "data": ticker,
                    "timestamp": datetime.now()
                }

                # Store in database
                await self._store_market_data(symbol, ticker)

                return ticker

        except Exception as e:
            self.logger.error(f"Failed to get ticker for {symbol}: {str(e)}")
            raise ExternalAPIException(f"Failed to get ticker: {str(e)}", "Delta Exchange")

    async def get_orderbook(self, symbol: str, depth: int = 20) -> Dict[str, Any]:
        """Get orderbook data for a symbol."""
        try:
            async with DeltaExchangeClient() as client:
                orderbook = await client.get_orderbook(symbol, depth)
                return orderbook

        except Exception as e:
            self.logger.error(f"Failed to get orderbook for {symbol}: {str(e)}")
            raise ExternalAPIException(f"Failed to get orderbook: {str(e)}", "Delta Exchange")

    async def get_products(self, use_cache: bool = True) -> List[Dict[str, Any]]:
        """Get all available products."""
        cache_key = "products"

        # Check cache first
        if use_cache and self._is_cache_valid(cache_key):
            return self._cache[cache_key]["data"]

        try:
            async with DeltaExchangeClient() as client:
                products = await client.get_products()

                # Cache the result
                self._cache[cache_key] = {
                    "data": products,
                    "timestamp": datetime.now()
                }

                return products

        except Exception as e:
            self.logger.error(f"Failed to get products: {str(e)}")
            raise ExternalAPIException(f"Failed to get products: {str(e)}", "Delta Exchange")

    async def get_multiple_tickers(self, symbols: List[str]) -> Dict[str, Dict[str, Any]]:
        """Get ticker data for multiple symbols."""
        tasks = []
        for symbol in symbols:
            tasks.append(self.get_ticker(symbol))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        tickers = {}
        for i, result in enumerate(results):
            symbol = symbols[i]
            if isinstance(result, Exception):
                self.logger.error(f"Failed to get ticker for {symbol}: {str(result)}")
                tickers[symbol] = None
            else:
                tickers[symbol] = result

        return tickers

    async def get_historical_data(
        self,
        symbol: str,
        start_time: datetime,
        end_time: datetime
    ) -> List[Dict[str, Any]]:
        """Get historical market data from database."""
        try:
            market_data = self.db.query(MarketData).filter(
                MarketData.symbol == symbol,
                MarketData.timestamp >= start_time,
                MarketData.timestamp <= end_time
            ).order_by(MarketData.timestamp).all()

            return [
                {
                    "symbol": data.symbol,
                    "price": float(data.price),
                    "volume": float(data.volume) if data.volume else None,
                    "bid": float(data.bid) if data.bid else None,
                    "ask": float(data.ask) if data.ask else None,
                    "timestamp": data.timestamp.isoformat()
                }
                for data in market_data
            ]

        except Exception as e:
            self.logger.error(f"Failed to get historical data for {symbol}: {str(e)}")
            raise

    async def _store_market_data(self, symbol: str, ticker_data: Dict[str, Any]) -> None:
        """Store market data in database."""
        try:
            # Check if ticker_data is None or empty
            if not ticker_data:
                self.logger.warning(f"Received null/empty ticker data for {symbol}, skipping storage")
                return

            # Validate that ticker_data is a dictionary
            if not isinstance(ticker_data, dict):
                self.logger.warning(f"Invalid ticker data format for {symbol}: {type(ticker_data)}, skipping storage")
                return

            market_data = MarketData(
                symbol=symbol,
                price=Decimal(str(ticker_data.get("close", 0))),
                volume=Decimal(str(ticker_data.get("volume", 0))) if ticker_data.get("volume") else None,
                bid=Decimal(str(ticker_data.get("bid", 0))) if ticker_data.get("bid") else None,
                ask=Decimal(str(ticker_data.get("ask", 0))) if ticker_data.get("ask") else None,
                high_24h=Decimal(str(ticker_data.get("high", 0))) if ticker_data.get("high") else None,
                low_24h=Decimal(str(ticker_data.get("low", 0))) if ticker_data.get("low") else None,
                change_24h=Decimal(str(ticker_data.get("change_24h", 0))) if ticker_data.get("change_24h") else None
            )

            self.db.add(market_data)
            self.db.commit()
            self.logger.info(f"Successfully stored market data for {symbol}")

        except Exception as e:
            self.logger.error(f"Failed to store market data for {symbol}: {str(e)}")
            self.db.rollback()

    def _is_cache_valid(self, cache_key: str) -> bool:
        """Check if cache entry is still valid."""
        if cache_key not in self._cache:
            return False

        cache_entry = self._cache[cache_key]
        age = (datetime.now() - cache_entry["timestamp"]).total_seconds()

        return age < self._cache_ttl

    def clear_cache(self) -> None:
        """Clear all cached data."""
        self._cache.clear()
        self.logger.info("Market data cache cleared")

    async def health_check(self) -> bool:
        """Check if market data service is healthy."""
        try:
            async with DeltaExchangeClient() as client:
                return await client.health_check()
        except Exception:
            return False