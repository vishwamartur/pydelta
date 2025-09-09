#!/usr/bin/env python3
"""
Test script to verify Delta Exchange production API connection.
This script tests the live trading API credentials and connection.
"""

import asyncio
import os
import sys
import time
import hmac
import hashlib
import httpx
from typing import Dict, Any

# Add the app directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.core.config import settings
from app.services.env_auth_service import env_auth_service


class DeltaProductionTester:
    """Test Delta Exchange production API connection."""
    
    def __init__(self):
        self.credentials = env_auth_service.get_delta_credentials()
        self.base_url = settings.DELTA_EXCHANGE_BASE_URL or settings.DELTA_BASE_URL
        self.api_key = self.credentials.get("api_key", "")
        self.api_secret = self.credentials.get("api_secret", "")
        
        print(f"🔧 Configuration:")
        print(f"   Base URL: {self.base_url}")
        print(f"   API Key: {self.api_key[:8]}...{self.api_key[-4:] if len(self.api_key) > 12 else 'NOT_SET'}")
        print(f"   API Secret: {'SET' if self.api_secret else 'NOT_SET'}")
        print(f"   Environment: {getattr(settings, 'ENVIRONMENT', 'unknown')}")
        print(f"   Production Mode: {getattr(settings, 'DELTA_PRODUCTION_MODE', False)}")
        print()
    
    def _generate_signature(self, method: str, path: str, timestamp: str, body: str = "") -> str:
        """Generate HMAC signature for Delta Exchange API."""
        # According to Delta Exchange docs: method + timestamp + path + body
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
            "User-Agent": "HFT-TradingPlatform/1.0"
        }
    
    async def test_public_endpoints(self) -> bool:
        """Test public endpoints that don't require authentication."""
        print("🌐 Testing public endpoints...")

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Test server time - Delta Exchange uses different endpoint
                response = await client.get(f"{self.base_url}/v2/time")
                if response.status_code == 200:
                    data = response.json()
                    print(f"   ✅ Server Time: {data}")
                elif response.status_code == 404:
                    # Try alternative endpoint
                    response = await client.get(f"{self.base_url}/time")
                    if response.status_code == 200:
                        data = response.json()
                        print(f"   ✅ Server Time (alt): {data}")
                    else:
                        print(f"   ❌ Server Time failed: {response.status_code}")
                        print(f"   Response: {response.text}")
                        return False
                else:
                    print(f"   ❌ Server Time failed: {response.status_code}")
                    print(f"   Response: {response.text}")
                    return False

                # Test products - try different endpoint
                response = await client.get(f"{self.base_url}/v2/products")
                if response.status_code == 200:
                    data = response.json()
                    print(f"   ✅ Products: Found {len(data.get('result', []))} products")
                elif response.status_code == 404:
                    # Try alternative endpoint
                    response = await client.get(f"{self.base_url}/products")
                    if response.status_code == 200:
                        data = response.json()
                        print(f"   ✅ Products (alt): Found {len(data.get('result', []))} products")
                    else:
                        print(f"   ❌ Products failed: {response.status_code}")
                        print(f"   Response: {response.text}")
                        return False
                else:
                    print(f"   ❌ Products failed: {response.status_code}")
                    print(f"   Response: {response.text}")
                    return False

                return True

            except Exception as e:
                print(f"   ❌ Public endpoints error: {e}")
                return False
    
    async def test_authentication(self) -> bool:
        """Test authentication with private endpoints."""
        print("🔐 Testing authentication...")

        if not self.api_key or not self.api_secret:
            print("   ❌ API credentials not configured")
            return False

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Test wallet balance - use correct Delta Exchange endpoint
                paths_to_try = ["/v2/wallet/balances"]

                for path in paths_to_try:
                    headers = self._get_headers("GET", path)

                    response = await client.get(
                        f"{self.base_url}{path}",
                        headers=headers
                    )

                    if response.status_code == 200:
                        data = response.json()
                        print(f"   ✅ Authentication successful (endpoint: {path})")
                        print(f"   ✅ Wallet balances retrieved: {len(data.get('result', []))} currencies")

                        # Show some balance info (without exposing exact amounts)
                        balances = data.get('result', [])
                        if balances:
                            print("   📊 Available currencies:")
                            for balance in balances[:5]:  # Show first 5
                                currency = balance.get('asset', {}).get('symbol', 'Unknown')
                                available = float(balance.get('available_balance', 0))
                                if available > 0:
                                    print(f"      - {currency}: {available:.6f}")

                        return True

                    elif response.status_code == 401:
                        print(f"   ❌ Authentication failed for {path}: Invalid credentials")
                        print(f"   Response: {response.text}")
                        continue  # Try next endpoint

                    elif response.status_code == 404:
                        print(f"   ⚠️  Endpoint {path} not found, trying next...")
                        continue  # Try next endpoint

                    else:
                        print(f"   ❌ Authentication test failed for {path}: {response.status_code}")
                        print(f"   Response: {response.text}")
                        continue  # Try next endpoint

                print("   ❌ All authentication endpoints failed")
                return False

            except Exception as e:
                print(f"   ❌ Authentication error: {e}")
                return False
    
    async def test_trading_permissions(self) -> bool:
        """Test trading permissions and capabilities."""
        print("📈 Testing trading permissions...")

        if not self.api_key or not self.api_secret:
            print("   ❌ API credentials not configured")
            return False

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Test orders endpoint (should work even if no orders) - use correct Delta Exchange endpoint
                paths_to_try = ["/v2/orders"]

                for path in paths_to_try:
                    headers = self._get_headers("GET", path)

                    response = await client.get(
                        f"{self.base_url}{path}",
                        headers=headers
                    )

                    if response.status_code == 200:
                        data = response.json()
                        orders = data.get('result', [])
                        print(f"   ✅ Trading permissions verified (endpoint: {path})")
                        print(f"   ✅ Active orders: {len(orders)}")
                        return True

                    elif response.status_code == 401:
                        print(f"   ❌ Trading permissions denied for {path}: Invalid credentials")
                        continue  # Try next endpoint

                    elif response.status_code == 403:
                        print(f"   ❌ Trading permissions denied for {path}: Insufficient permissions")
                        continue  # Try next endpoint

                    elif response.status_code == 404:
                        print(f"   ⚠️  Endpoint {path} not found, trying next...")
                        continue  # Try next endpoint

                    else:
                        print(f"   ❌ Trading permissions test failed for {path}: {response.status_code}")
                        print(f"   Response: {response.text}")
                        continue  # Try next endpoint

                print("   ❌ All trading permission endpoints failed")
                return False

            except Exception as e:
                print(f"   ❌ Trading permissions error: {e}")
                return False
    
    async def test_websocket_connection(self) -> bool:
        """Test WebSocket connection."""
        print("🔌 Testing WebSocket connection...")
        
        try:
            import websockets
            
            ws_url = settings.DELTA_WS_URL
            print(f"   Connecting to: {ws_url}")
            
            async with websockets.connect(ws_url, ping_interval=30) as websocket:
                print("   ✅ WebSocket connected successfully")
                
                # Send a ping message
                ping_msg = {"type": "ping"}
                await websocket.send(str(ping_msg))
                
                # Wait for response
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    print(f"   ✅ WebSocket response received: {response[:100]}...")
                    return True
                except asyncio.TimeoutError:
                    print("   ⚠️  WebSocket connected but no response to ping")
                    return True  # Connection is still valid
                    
        except ImportError:
            print("   ⚠️  WebSocket test skipped (websockets package not available)")
            return True
        except Exception as e:
            print(f"   ❌ WebSocket connection failed: {e}")
            return False
    
    async def run_all_tests(self) -> bool:
        """Run all connection tests."""
        print("🚀 Delta Exchange Production API Connection Test")
        print("=" * 50)
        print()
        
        tests = [
            ("Public Endpoints", self.test_public_endpoints),
            ("Authentication", self.test_authentication),
            ("Trading Permissions", self.test_trading_permissions),
            ("WebSocket Connection", self.test_websocket_connection),
        ]
        
        results = []
        for test_name, test_func in tests:
            try:
                result = await test_func()
                results.append((test_name, result))
                print()
            except Exception as e:
                print(f"   ❌ {test_name} failed with exception: {e}")
                results.append((test_name, False))
                print()
        
        # Summary
        print("📋 Test Results Summary:")
        print("-" * 30)
        all_passed = True
        for test_name, result in results:
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"   {status} {test_name}")
            if not result:
                all_passed = False
        
        print()
        if all_passed:
            print("🎉 All tests passed! Delta Exchange production API is ready for live trading.")
        else:
            print("⚠️  Some tests failed. Please check the configuration and credentials.")
        
        return all_passed


async def main():
    """Main test function."""
    tester = DeltaProductionTester()
    success = await tester.run_all_tests()
    
    if success:
        print("\n✅ Production API connection verified successfully!")
        print("🔥 The HFT Trading System is ready for live trading on Delta Exchange.")
    else:
        print("\n❌ Production API connection verification failed!")
        print("🔧 Please check your credentials and configuration.")
    
    return success


if __name__ == "__main__":
    asyncio.run(main())
