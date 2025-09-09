"""
Environment-based authentication service.
Uses environment variables for API credentials instead of user authentication.
"""
import os
from typing import Optional, Dict, Any
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)


class EnvironmentAuthService:
    """Authentication service using environment variables."""
    
    def __init__(self):
        # Try new environment variable names first, fallback to old ones
        self.delta_api_key = (
            getattr(settings, 'DELTA_EXCHANGE_API_KEY', '') or
            getattr(settings, 'DELTA_API_KEY', '')
        )
        self.delta_api_secret = (
            getattr(settings, 'DELTA_EXCHANGE_API_SECRET', '') or
            getattr(settings, 'DELTA_API_SECRET', '')
        )
        self.delta_account_username = getattr(settings, 'DELTA_ACCOUNT_USERNAME', '')
        self.trading_enabled = getattr(settings, 'TRADING_ENABLED', True)
        self.production_mode = getattr(settings, 'DELTA_PRODUCTION_MODE', True)
        
        # Log configuration status (without exposing secrets)
        logger.info(
            "Environment auth service initialized",
            delta_api_configured=bool(self.delta_api_key and self.delta_api_secret),
            delta_account_username=self.delta_account_username,
            trading_enabled=self.trading_enabled,
            production_mode=self.production_mode,
            environment=getattr(settings, 'ENVIRONMENT', 'development')
        )
    
    def get_delta_credentials(self) -> Dict[str, str]:
        """Get Delta Exchange API credentials."""
        if not self.delta_api_key or not self.delta_api_secret:
            logger.warning("Delta Exchange API credentials not configured")
            return {}

        return {
            "api_key": self.delta_api_key,
            "api_secret": self.delta_api_secret,
            "account_username": self.delta_account_username
        }
    
    def is_trading_enabled(self) -> bool:
        """Check if trading operations are enabled."""
        return self.trading_enabled and bool(self.delta_api_key and self.delta_api_secret)
    
    def validate_delta_credentials(self) -> bool:
        """Validate that Delta Exchange credentials are configured."""
        credentials = self.get_delta_credentials()
        return bool(credentials.get("api_key") and credentials.get("api_secret"))
    
    def get_trading_config(self) -> Dict[str, Any]:
        """Get trading configuration from environment."""
        return {
            "default_leverage": getattr(settings, 'DEFAULT_LEVERAGE', 1),
            "max_position_size": getattr(settings, 'MAX_POSITION_SIZE', 10000.0),
            "risk_management_enabled": getattr(settings, 'RISK_MANAGEMENT_ENABLED', True),
            "trading_enabled": self.is_trading_enabled()
        }
    
    def create_mock_user(self) -> Dict[str, Any]:
        """Create a mock user object for API compatibility."""
        return {
            "id": 1,
            "username": self.delta_account_username or "env_user",
            "email": f"{self.delta_account_username}@delta.exchange" if self.delta_account_username else "env@trading.local",
            "is_active": True,
            "delta_api_key": self.delta_api_key,
            "delta_api_secret": self.delta_api_secret,
            "delta_account_username": self.delta_account_username,
            "trading_config": self.get_trading_config()
        }


# Global instance
env_auth_service = EnvironmentAuthService()


def get_current_user() -> Dict[str, Any]:
    """
    Replacement for user authentication dependency.
    Returns a mock user with environment-based credentials.
    """
    return env_auth_service.create_mock_user()


def get_delta_credentials() -> Dict[str, str]:
    """Get Delta Exchange API credentials from environment."""
    return env_auth_service.get_delta_credentials()


def validate_trading_access() -> bool:
    """Validate that trading operations are allowed."""
    return env_auth_service.is_trading_enabled()


def get_trading_config() -> Dict[str, Any]:
    """Get trading configuration."""
    return env_auth_service.get_trading_config()
