#!/usr/bin/env python3
"""
Simple test to verify Delta Exchange API connectivity and credentials.
"""

import asyncio
import httpx
import json
import os
import sys

# Add the app directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.core.config import settings


async def test_basic_connectivity():
    """Test basic connectivity to Delta Exchange."""
    print("🔍 Testing basic connectivity to Delta Exchange...")
    
    base_urls = [
        "https://api.delta.exchange",
        "https://api.delta.exchange/v2",
        "https://testnet-api.delta.exchange"
    ]
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for base_url in base_urls:
            print(f"\n📡 Testing: {base_url}")
            
            # Try different public endpoints
            endpoints = [
                "/",
                "/v2/time",
                "/time",
                "/v2/products",
                "/products",
                "/v2/tickers",
                "/tickers",
                "/v2/l2orderbook/BTCUSDT",
                "/l2orderbook/BTCUSDT"
            ]
            
            for endpoint in endpoints:
                try:
                    url = f"{base_url}{endpoint}"
                    response = await client.get(url)
                    
                    if response.status_code == 200:
                        try:
                            data = response.json()
                            print(f"   ✅ {endpoint}: {response.status_code} - {type(data)} with {len(str(data))} chars")
                            if isinstance(data, dict) and 'result' in data:
                                result = data['result']
                                if isinstance(result, list):
                                    print(f"      📊 Result contains {len(result)} items")
                                elif isinstance(result, dict):
                                    print(f"      📊 Result contains {len(result)} keys")
                        except:
                            print(f"   ✅ {endpoint}: {response.status_code} - Non-JSON response")
                    elif response.status_code == 404:
                        print(f"   ⚠️  {endpoint}: Not found")
                    else:
                        print(f"   ❌ {endpoint}: {response.status_code}")
                        
                except Exception as e:
                    print(f"   ❌ {endpoint}: Error - {e}")


async def test_credentials_format():
    """Test the format of our credentials."""
    print("\n🔑 Testing credentials format...")
    
    api_key = getattr(settings, 'DELTA_EXCHANGE_API_KEY', '') or getattr(settings, 'DELTA_API_KEY', '')
    api_secret = getattr(settings, 'DELTA_EXCHANGE_API_SECRET', '') or getattr(settings, 'DELTA_API_SECRET', '')
    
    print(f"   API Key length: {len(api_key)}")
    print(f"   API Key format: {api_key[:8]}...{api_key[-4:] if len(api_key) > 12 else 'SHORT'}")
    print(f"   API Secret length: {len(api_secret)}")
    print(f"   API Secret format: {api_secret[:8]}...{api_secret[-4:] if len(api_secret) > 12 else 'SHORT'}")
    
    # Check if they look like valid formats
    if len(api_key) < 10:
        print("   ⚠️  API Key seems too short")
    if len(api_secret) < 20:
        print("   ⚠️  API Secret seems too short")
    
    # Check for common issues
    if ' ' in api_key or ' ' in api_secret:
        print("   ⚠️  Credentials contain spaces")
    if '\n' in api_key or '\n' in api_secret:
        print("   ⚠️  Credentials contain newlines")


async def test_environment_variables():
    """Test environment variable loading."""
    print("\n🌍 Testing environment variables...")
    
    env_vars = [
        'DELTA_API_KEY',
        'DELTA_API_SECRET', 
        'DELTA_EXCHANGE_API_KEY',
        'DELTA_EXCHANGE_API_SECRET',
        'DELTA_BASE_URL',
        'DELTA_EXCHANGE_BASE_URL',
        'ENVIRONMENT',
        'DELTA_PRODUCTION_MODE'
    ]
    
    for var in env_vars:
        value = os.getenv(var, 'NOT_SET')
        if 'SECRET' in var or 'KEY' in var:
            if value != 'NOT_SET':
                print(f"   {var}: SET (length: {len(value)})")
            else:
                print(f"   {var}: NOT_SET")
        else:
            print(f"   {var}: {value}")


async def test_settings_loading():
    """Test settings loading from pydantic."""
    print("\n⚙️  Testing settings loading...")
    
    attrs = [
        'DELTA_API_KEY',
        'DELTA_API_SECRET',
        'DELTA_EXCHANGE_API_KEY', 
        'DELTA_EXCHANGE_API_SECRET',
        'DELTA_BASE_URL',
        'DELTA_EXCHANGE_BASE_URL',
        'ENVIRONMENT',
        'DELTA_PRODUCTION_MODE'
    ]
    
    for attr in attrs:
        value = getattr(settings, attr, 'NOT_SET')
        if 'SECRET' in attr or 'KEY' in attr:
            if value and value != 'NOT_SET':
                print(f"   settings.{attr}: SET (length: {len(value)})")
            else:
                print(f"   settings.{attr}: NOT_SET")
        else:
            print(f"   settings.{attr}: {value}")


async def main():
    """Main test function."""
    print("🚀 Delta Exchange Simple Connectivity Test")
    print("=" * 50)
    
    await test_environment_variables()
    await test_settings_loading()
    await test_credentials_format()
    await test_basic_connectivity()
    
    print("\n✅ Simple connectivity test completed!")
    print("🔍 Check the results above to identify any issues.")


if __name__ == "__main__":
    asyncio.run(main())
