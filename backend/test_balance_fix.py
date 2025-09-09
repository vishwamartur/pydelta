#!/usr/bin/env python3
"""
Test script to verify the account balance endpoint fix.
"""
import asyncio
import json
from app.services.delta_exchange_service import DeltaExchangeService
from app.core.auth import get_delta_credentials

async def test_balance_parsing():
    """Test the balance parsing logic with real Delta Exchange data."""
    print("🧪 Testing Delta Exchange balance parsing...")
    
    try:
        # Get credentials
        credentials = get_delta_credentials()
        print(f"✅ Credentials loaded for API key: {credentials['api_key'][:8]}...")
        
        # Create service
        delta_service = DeltaExchangeService(
            api_key=credentials["api_key"],
            api_secret=credentials["api_secret"]
        )
        
        # Get balance data
        print("📡 Fetching balance data from Delta Exchange...")
        balance_data = await delta_service.get_account_balance()
        
        print(f"✅ Raw balance data received: {json.dumps(balance_data, indent=2)}")
        
        # Test the parsing logic
        balances = []
        for balance in balance_data.get("result", []):
            print(f"🔍 Processing balance item: {json.dumps(balance, indent=2)}")
            
            # Handle nested asset structure from Delta Exchange API
            asset_info = balance.get("asset", {})
            currency = asset_info.get("symbol", "UNKNOWN") if isinstance(asset_info, dict) else str(asset_info)
            
            balance_item = {
                "currency": currency,
                "available_balance": float(balance.get("available_balance", 0)),
                "total_balance": float(balance.get("balance", 0)),
                "reserved_balance": float(balance.get("reserved_balance", 0))
            }
            
            balances.append(balance_item)
            print(f"✅ Parsed balance: {json.dumps(balance_item, indent=2)}")
        
        print(f"🎉 Successfully parsed {len(balances)} balance entries!")
        print(f"📊 Final balances: {json.dumps(balances, indent=2)}")
        
        return balances
        
    except Exception as e:
        print(f"❌ Error testing balance parsing: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    asyncio.run(test_balance_parsing())
