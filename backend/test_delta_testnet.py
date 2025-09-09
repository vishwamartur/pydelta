#!/usr/bin/env python3
"""
Test script to verify if the credentials work with Delta Exchange testnet.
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


class DeltaTestnetTester:
    """Test Delta Exchange testnet API connection."""
    
    def __init__(self):
        # Get credentials from settings
        self.api_key = (
            getattr(settings, 'DELTA_EXCHANGE_API_KEY', '') or 
            getattr(settings, 'DELTA_API_KEY', '')
        )
        self.api_secret = (
            getattr(settings, 'DELTA_EXCHANGE_API_SECRET', '') or 
            getattr(settings, 'DELTA_API_SECRET', '')
        )
        
        # Test different base URLs
        self.test_urls = [
            "https://testnet-api.delta.exchange",  # Testnet
            "https://api.delta.exchange",          # Production
            "https://api.india.delta.exchange",    # India production
            "https://testnet-api.india.delta.exchange"  # India testnet
        ]
        
        print(f"🔧 Configuration:")
        print(f"   API Key: {self.api_key[:8]}...{self.api_key[-4:] if len(self.api_key) > 12 else 'NOT_SET'}")
        print(f"   API Secret: {'SET' if self.api_secret else 'NOT_SET'}")
        print()
    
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
            "User-Agent": "HFT-TradingPlatform/1.0"
        }
    
    async def test_url(self, base_url: str) -> Dict[str, Any]:
        """Test a specific base URL."""
        print(f"🌐 Testing: {base_url}")
        results = {
            "base_url": base_url,
            "public_works": False,
            "auth_works": False,
            "orders_work": False,
            "error_messages": []
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Test public endpoint
                response = await client.get(f"{base_url}/v2/products")
                if response.status_code == 200:
                    data = response.json()
                    products_count = len(data.get('result', []))
                    print(f"   ✅ Public API: {products_count} products")
                    results["public_works"] = True
                else:
                    print(f"   ❌ Public API failed: {response.status_code}")
                    results["error_messages"].append(f"Public API: {response.status_code}")
                
                # Test authentication
                if self.api_key and self.api_secret:
                    path = "/v2/wallet/balances"
                    headers = self._get_headers("GET", path)
                    
                    response = await client.get(f"{base_url}{path}", headers=headers)
                    
                    if response.status_code == 200:
                        data = response.json()
                        balances_count = len(data.get('result', []))
                        print(f"   ✅ Authentication: {balances_count} wallet balances")
                        results["auth_works"] = True
                        
                        # Test orders endpoint
                        path = "/v2/orders"
                        headers = self._get_headers("GET", path)
                        response = await client.get(f"{base_url}{path}", headers=headers)
                        
                        if response.status_code == 200:
                            data = response.json()
                            orders_count = len(data.get('result', []))
                            print(f"   ✅ Orders API: {orders_count} active orders")
                            results["orders_work"] = True
                        else:
                            print(f"   ❌ Orders API failed: {response.status_code}")
                            results["error_messages"].append(f"Orders API: {response.status_code}")
                            
                    elif response.status_code == 401:
                        error_data = response.json()
                        error_code = error_data.get('error', {}).get('code', 'unknown')
                        print(f"   ❌ Authentication failed: {error_code}")
                        results["error_messages"].append(f"Auth: {error_code}")
                    else:
                        print(f"   ❌ Authentication failed: {response.status_code}")
                        results["error_messages"].append(f"Auth: {response.status_code}")
                else:
                    print(f"   ⚠️  Skipping auth test - no credentials")
                    
            except Exception as e:
                print(f"   ❌ Connection error: {e}")
                results["error_messages"].append(f"Connection: {e}")
        
        print()
        return results
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run tests against all URLs."""
        print("🚀 Delta Exchange Multi-Environment Test")
        print("=" * 50)
        print()
        
        all_results = {}
        
        for base_url in self.test_urls:
            results = await self.test_url(base_url)
            all_results[base_url] = results
        
        # Summary
        print("📋 Test Results Summary:")
        print("-" * 50)
        
        working_envs = []
        for base_url, results in all_results.items():
            env_name = base_url.replace("https://", "").replace("api.", "").replace(".delta.exchange", "")
            
            status_parts = []
            if results["public_works"]:
                status_parts.append("Public✅")
            if results["auth_works"]:
                status_parts.append("Auth✅")
            if results["orders_work"]:
                status_parts.append("Orders✅")
            
            if results["auth_works"] and results["orders_work"]:
                working_envs.append(base_url)
                print(f"   🎉 {env_name}: FULLY WORKING - {', '.join(status_parts)}")
            elif results["public_works"]:
                print(f"   ⚠️  {env_name}: PUBLIC ONLY - {', '.join(status_parts)}")
                if results["error_messages"]:
                    print(f"      Errors: {', '.join(results['error_messages'])}")
            else:
                print(f"   ❌ {env_name}: NOT WORKING")
                if results["error_messages"]:
                    print(f"      Errors: {', '.join(results['error_messages'])}")
        
        print()
        if working_envs:
            print(f"✅ Found {len(working_envs)} working environment(s):")
            for env in working_envs:
                print(f"   🔥 {env}")
            print("\n🎯 Recommendation: Update your configuration to use the working environment.")
        else:
            print("❌ No fully working environments found.")
            print("🔧 Please check your API credentials or contact Delta Exchange support.")
        
        return all_results


async def main():
    """Main test function."""
    tester = DeltaTestnetTester()
    results = await tester.run_all_tests()
    
    # Find the best working environment
    working_envs = [url for url, result in results.items() 
                   if result["auth_works"] and result["orders_work"]]
    
    if working_envs:
        print(f"\n🎉 SUCCESS: Your credentials work with {len(working_envs)} environment(s)!")
        print("🔥 The HFT Trading System can connect to Delta Exchange.")
        return True
    else:
        print(f"\n❌ FAILURE: Your credentials don't work with any tested environment.")
        print("🔧 Please verify your API credentials with Delta Exchange.")
        return False


if __name__ == "__main__":
    asyncio.run(main())
