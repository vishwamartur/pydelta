"""
Delta Exchange API client for REST API operations.
"""
import hashlib
import hmac
import time
from typing import Dict, Any, Optional, List
from urllib.parse import urlencode
import httpx
import asyncio
from decimal import Decimal

from app.core.config import settings
from app.core.logging import LoggerMixin
from app.core.exceptions import ExternalAPIException


class DeltaExchangeClient(LoggerMixin):
    """Delta Exchange REST API client."""

    def __init__(self, api_key: str = None, api_secret: str = None):
        self.api_key = api_key or settings.DELTA_API_KEY
        self.api_secret = api_secret or settings.DELTA_API_SECRET
        self.base_url = settings.DELTA_BASE_URL
        self.session = None

    async def __aenter__(self):
        """Async context manager entry."""
        self.session = httpx.AsyncClient(
            timeout=30.0,
            limits=httpx.Limits(max_keepalive_connections=20, max_connections=100)
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.aclose()

    def _generate_signature(self, method: str, path: str, timestamp: str, body: str = "") -> str:
        """Generate HMAC signature for Delta Exchange API."""
        message = method + timestamp + path + body
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return signature

    def _get_headers(self, method: str, path: str, body: str = "") -> Dict[str, str]:
        """Get headers with authentication signature."""
        timestamp = str(int(time.time()))
        signature = self._generate_signature(method, path, timestamp, body)

        return {
            "api-key": self.api_key,
            "signature": signature,
            "timestamp": timestamp,
            "Content-Type": "application/json",
            "User-Agent": "TradingPlatform/1.0"
        }

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make authenticated request to Delta Exchange API."""
        if not self.session:
            raise ExternalAPIException("Client session not initialized", "Delta Exchange")

        url = f"{self.base_url}{endpoint}"
        body = ""
        signature_path = endpoint

        if method.upper() == "GET" and params:
            query_string = urlencode(params)
            url += "?" + query_string
            # For signature generation, include the query string in the path
            signature_path = endpoint + "?" + query_string
        elif data:
            import json
            body = json.dumps(data)

        headers = self._get_headers(method.upper(), signature_path, body)

        try:
            self.logger.info(f"Making {method} request to {endpoint}")

            response = await self.session.request(
                method=method,
                url=url,
                headers=headers,
                content=body if body else None,
                params=params if method.upper() == "GET" else None
            )

            response.raise_for_status()
            result = response.json()

            self.logger.info(f"Request successful: {method} {endpoint}")
            return result

        except httpx.HTTPStatusError as e:
            error_msg = f"HTTP {e.response.status_code}: {e.response.text}"
            self.logger.error(f"Delta Exchange API error: {error_msg}")
            raise ExternalAPIException(error_msg, "Delta Exchange")

        except httpx.RequestError as e:
            error_msg = f"Request failed: {str(e)}"
            self.logger.error(f"Delta Exchange request error: {error_msg}")
            raise ExternalAPIException(error_msg, "Delta Exchange")

    # Account and Balance Methods
    async def get_account_info(self) -> Dict[str, Any]:
        """Get account information."""
        return await self._make_request("GET", "/v2/profile")

    async def get_balances(self) -> List[Dict[str, Any]]:
        """Get account balances."""
        response = await self._make_request("GET", "/v2/wallet/balances")
        return response.get("result", [])

    async def get_positions(self, underlying_asset_symbol: str = None) -> List[Dict[str, Any]]:
        """Get open positions."""
        params = {}
        if underlying_asset_symbol:
            params["underlying_asset_symbol"] = underlying_asset_symbol
        else:
            # Get all positions by using a common underlying asset
            # For crypto trading, we'll use BTC as default
            params["underlying_asset_symbol"] = "BTC"

        response = await self._make_request("GET", "/v2/positions", params=params)
        return response.get("result", [])

    # Market Data Methods
    async def get_products(self) -> List[Dict[str, Any]]:
        """Get all available products."""
        response = await self._make_request("GET", "/v2/products")
        return response.get("result", [])

    async def get_ticker(self, symbol: str) -> Dict[str, Any]:
        """Get ticker for a specific symbol."""
        response = await self._make_request("GET", f"/v2/tickers/{symbol}")
        return response.get("result", {})

    async def get_orderbook(self, symbol: str, depth: int = 20) -> Dict[str, Any]:
        """Get orderbook for a symbol."""
        params = {"depth": depth}
        response = await self._make_request("GET", f"/v2/l2orderbook/{symbol}", params=params)
        return response.get("result", {})

    # Trading Methods
    async def place_order(
        self,
        product_id: int,
        side: str,
        size: str,
        order_type: str,
        price: Optional[str] = None,
        stop_price: Optional[str] = None,
        time_in_force: str = "gtc",
        reduce_only: bool = False,
        post_only: bool = False,
        client_order_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Place a new order."""
        data = {
            "product_id": product_id,
            "side": side,
            "size": size,
            "order_type": order_type,
            "time_in_force": time_in_force,
            "reduce_only": reduce_only,
            "post_only": post_only
        }

        if price:
            data["limit_price"] = price
        if stop_price:
            data["stop_price"] = stop_price
        if client_order_id:
            data["client_order_id"] = client_order_id

        response = await self._make_request("POST", "/v2/orders", data=data)
        return response.get("result", {})

    async def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """Cancel an existing order."""
        response = await self._make_request("DELETE", f"/v2/orders/{order_id}")
        return response.get("result", {})

    async def cancel_all_orders(self, product_id: Optional[int] = None) -> Dict[str, Any]:
        """Cancel all orders or all orders for a specific product."""
        data = {}
        if product_id:
            data["product_id"] = product_id

        response = await self._make_request("DELETE", "/v2/orders/all", data=data)
        return response.get("result", {})

    async def modify_order(
        self,
        order_id: str,
        size: Optional[str] = None,
        price: Optional[str] = None
    ) -> Dict[str, Any]:
        """Modify an existing order."""
        data = {}
        if size:
            data["size"] = size
        if price:
            data["limit_price"] = price

        response = await self._make_request("PUT", f"/v2/orders/{order_id}", data=data)
        return response.get("result", {})

    async def get_orders(
        self,
        product_ids: Optional[List[int]] = None,
        states: Optional[List[str]] = None,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        page_size: int = 100
    ) -> List[Dict[str, Any]]:
        """Get orders with optional filters."""
        params = {"page_size": page_size}

        if product_ids:
            params["product_ids"] = ",".join(map(str, product_ids))
        if states:
            params["states"] = ",".join(states)
        if start_time:
            params["start_time"] = start_time
        if end_time:
            params["end_time"] = end_time

        response = await self._make_request("GET", "/v2/orders", params=params)
        return response.get("result", [])

    async def get_order(self, order_id: str) -> Dict[str, Any]:
        """Get a specific order by ID."""
        response = await self._make_request("GET", f"/v2/orders/{order_id}")
        return response.get("result", {})

    async def get_fills(
        self,
        product_ids: Optional[List[int]] = None,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        page_size: int = 100
    ) -> List[Dict[str, Any]]:
        """Get trade fills."""
        params = {"page_size": page_size}

        if product_ids:
            params["product_ids"] = ",".join(map(str, product_ids))
        if start_time:
            params["start_time"] = start_time
        if end_time:
            params["end_time"] = end_time

        response = await self._make_request("GET", "/v2/fills", params=params)
        return response.get("result", [])

    # Utility Methods
    async def get_product_by_symbol(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get product information by symbol."""
        products = await self.get_products()
        for product in products:
            if product.get("symbol") == symbol:
                return product
        return None

    async def health_check(self) -> bool:
        """Check if the API is accessible."""
        try:
            await self._make_request("GET", "/v2/products")
            return True
        except Exception:
            return False