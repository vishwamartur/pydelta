#!/usr/bin/env python3
"""
Debug script to check the exact format and content of our credentials.
"""

import os
import sys

# Add the app directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.core.config import settings


def debug_credentials():
    """Debug the credentials format and content."""
    print("🔍 Debugging Delta Exchange API Credentials")
    print("=" * 50)
    
    # Check environment variables directly
    print("\n📁 Environment Variables (from os.getenv):")
    env_vars = [
        'DELTA_API_KEY',
        'DELTA_API_SECRET',
        'DELTA_EXCHANGE_API_KEY', 
        'DELTA_EXCHANGE_API_SECRET',
        'DELTA_BASE_URL',
        'DELTA_EXCHANGE_BASE_URL'
    ]
    
    for var in env_vars:
        value = os.getenv(var)
        if value:
            if 'SECRET' in var or 'KEY' in var:
                print(f"   {var}: '{value[:10]}...{value[-10:]}' (length: {len(value)})")
                # Check for common issues
                if value.startswith(' ') or value.endswith(' '):
                    print(f"      ⚠️  WARNING: {var} has leading/trailing spaces!")
                if '\n' in value or '\r' in value:
                    print(f"      ⚠️  WARNING: {var} contains newline characters!")
                if not value.replace(' ', '').replace('\n', '').replace('\r', ''):
                    print(f"      ⚠️  WARNING: {var} is empty or only whitespace!")
            else:
                print(f"   {var}: '{value}'")
        else:
            print(f"   {var}: NOT_SET")
    
    # Check settings values
    print("\n⚙️  Settings Values (from pydantic):")
    settings_attrs = [
        'DELTA_API_KEY',
        'DELTA_API_SECRET',
        'DELTA_EXCHANGE_API_KEY',
        'DELTA_EXCHANGE_API_SECRET',
        'DELTA_BASE_URL',
        'DELTA_EXCHANGE_BASE_URL'
    ]
    
    for attr in settings_attrs:
        value = getattr(settings, attr, None)
        if value:
            if 'SECRET' in attr or 'KEY' in attr:
                print(f"   settings.{attr}: '{value[:10]}...{value[-10:]}' (length: {len(value)})")
                # Check for common issues
                if value.startswith(' ') or value.endswith(' '):
                    print(f"      ⚠️  WARNING: settings.{attr} has leading/trailing spaces!")
                if '\n' in value or '\r' in value:
                    print(f"      ⚠️  WARNING: settings.{attr} contains newline characters!")
            else:
                print(f"   settings.{attr}: '{value}'")
        else:
            print(f"   settings.{attr}: NOT_SET")
    
    # Get the actual credentials that will be used
    print("\n🔑 Actual Credentials Being Used:")
    
    # This is how the env_auth_service gets credentials
    delta_api_key = (
        getattr(settings, 'DELTA_EXCHANGE_API_KEY', '') or 
        getattr(settings, 'DELTA_API_KEY', '')
    )
    delta_api_secret = (
        getattr(settings, 'DELTA_EXCHANGE_API_SECRET', '') or 
        getattr(settings, 'DELTA_API_SECRET', '')
    )
    
    print(f"   Final API Key: '{delta_api_key[:10]}...{delta_api_key[-10:]}' (length: {len(delta_api_key)})")
    print(f"   Final API Secret: '{delta_api_secret[:10]}...{delta_api_secret[-10:]}' (length: {len(delta_api_secret)})")
    
    # Character analysis
    print("\n🔬 Character Analysis:")
    print(f"   API Key characters: {[ord(c) for c in delta_api_key[:5]]}... (first 5 chars)")
    print(f"   API Secret characters: {[ord(c) for c in delta_api_secret[:5]]}... (first 5 chars)")
    
    # Check if they're alphanumeric
    print(f"   API Key is alphanumeric: {delta_api_key.isalnum()}")
    print(f"   API Secret is alphanumeric: {delta_api_secret.isalnum()}")
    
    # Check for specific characters
    special_chars = [' ', '\n', '\r', '\t', '"', "'", '\\']
    for char in special_chars:
        if char in delta_api_key:
            print(f"   ⚠️  API Key contains '{repr(char)}'")
        if char in delta_api_secret:
            print(f"   ⚠️  API Secret contains '{repr(char)}'")
    
    print("\n✅ Credential debug completed!")
    
    # Show the exact values for verification (be careful with this in production)
    print("\n🚨 EXACT VALUES (for verification only - DO NOT SHARE):")
    print(f"   API Key: '{delta_api_key}'")
    print(f"   API Secret: '{delta_api_secret}'")


if __name__ == "__main__":
    debug_credentials()
