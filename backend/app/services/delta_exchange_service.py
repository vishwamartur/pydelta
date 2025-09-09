"""
Delta Exchange API service for trading operations.
"""
import hashlib
import hmac
import time
from typing import Dict, Any, Optional, List
import httpx
import json
from urllib.parse import urlencode

from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)


class DeltaExchangeService:
    """Service for interacting with Delta Exchange API."""
    
    def __init__(self, api_key: str, api_secret: str):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = settings.DELTA_BASE_URL
        self.client = httpx.AsyncClient(timeout=30.0)
    
    def _generate_signature(self, method: str, endpoint: str, payload: str = "") -> str:
        """Generate HMAC signature for Delta Exchange API."""
        timestamp = str(int(time.time()))
        message = method + timestamp + endpoint + payload
        signature = hmac.new(
            self.api_secret.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        return signature, timestamp
    
    def _get_headers(self, method: str, endpoint: str, payload: str = "") -> Dict[str, str]:
        """Get headers for Delta Exchange API request."""
        signature, timestamp = self._generate_signature(method, endpoint, payload)
        
        return {
            "api-key": self.api_key,
            "signature": signature,
            "timestamp": timestamp,
            "Content-Type": "application/json"
        }
    
    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Make authenticated request to Delta Exchange API."""
        url = f"{self.base_url}{endpoint}"
        
        # Prepare payload for signature
        payload = ""
        if method.upper() in ["POST", "PUT", "PATCH"] and data:
            payload = json.dumps(data, separators=(',', ':'))
        elif method.upper() == "GET" and params:
            payload = urlencode(sorted(params.items()))
            if payload:
                endpoint += f"?{payload}"
        
        headers = self._get_headers(method.upper(), endpoint, payload)
        
        try:
            if method.upper() == "GET":
                response = await self.client.get(url, headers=headers, params=params)
            elif method.upper() == "POST":
                response = await self.client.post(url, headers=headers, json=data)
            elif method.upper() == "DELETE":
                response = await self.client.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Delta Exchange API error: {e.response.status_code} - {e.response.text}")
            raise Exception(f"API request failed: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Request failed: {e}")
            raise
    
    async def get_account_balance(self) -> Dict[str, Any]:
        """Get account balance."""
        return await self._make_request("GET", "/v2/wallet/balances")
    
    async def get_positions(self) -> Dict[str, Any]:
        """Get current positions."""
        return await self._make_request("GET", "/v2/positions")
    
    async def get_orders(
        self,
        symbol: Optional[str] = None,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get orders."""
        params = {}
        if symbol:
            params["product_symbol"] = symbol
        if status:
            params["state"] = status
        
        return await self._make_request("GET", "/v2/orders", params=params)
    
    async def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = "GTC",
        reduce_only: bool = False,
        post_only: bool = False
    ) -> Dict[str, Any]:
        """Place a new order."""
        # First, get product ID for the symbol
        products = await self.get_products()
        product_id = None
        
        for product in products.get("result", []):
            if product["symbol"] == symbol:
                product_id = product["id"]
                break
        
        if not product_id:
            raise Exception(f"Product not found for symbol: {symbol}")
        
        order_data = {
            "product_id": product_id,
            "side": side,
            "size": str(quantity),
            "order_type": order_type,
            "time_in_force": time_in_force,
            "reduce_only": reduce_only,
            "post_only": post_only
        }
        
        if price:
            order_data["limit_price"] = str(price)
        
        if stop_price:
            order_data["stop_price"] = str(stop_price)
        
        return await self._make_request("POST", "/v2/orders", data=order_data)
    
    async def cancel_order(self, order_id: str) -> Dict[str, Any]:
        """Cancel an order."""
        return await self._make_request("DELETE", f"/v2/orders/{order_id}")
    
    async def get_products(self) -> Dict[str, Any]:
        """Get available trading products."""
        return await self._make_request("GET", "/v2/products")
    
    async def get_ticker(self, symbol: str) -> Dict[str, Any]:
        """Get ticker data for a symbol."""
        return await self._make_request("GET", f"/v2/tickers/{symbol}")
    
    async def get_orderbook(self, symbol: str) -> Dict[str, Any]:
        """Get orderbook for a symbol."""
        return await self._make_request("GET", f"/v2/l2orderbook/{symbol}")
    
    async def get_trades(self, symbol: str, limit: int = 100) -> Dict[str, Any]:
        """Get recent trades for a symbol."""
        params = {"limit": limit}
        return await self._make_request("GET", f"/v2/trades/{symbol}", params=params)
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
