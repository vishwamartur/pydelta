"""
Application configuration settings.
"""
import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import validator


class Settings(BaseSettings):
    """Application settings."""

    model_config = {
        "extra": "allow",
        "env_file": ".env",
        "case_sensitive": True
    }

    # Database
    DATABASE_URL: str = "postgresql://trading_user:trading_password@localhost:5432/trading_platform"
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "trading_platform"
    DATABASE_USER: str = "trading_user"
    DATABASE_PASSWORD: str = "trading_password"

    # Delta Exchange API - LIVE PRODUCTION CREDENTIALS
    # Account: icy-moon-91536944
    DELTA_API_KEY: str = ""
    DELTA_API_SECRET: str = ""
    DELTA_EXCHANGE_API_KEY: str = ""
    DELTA_EXCHANGE_API_SECRET: str = ""
    DELTA_ACCOUNT_USERNAME: str = ""
    DELTA_BASE_URL: str = "https://api.india.delta.exchange"
    DELTA_EXCHANGE_BASE_URL: str = "https://api.india.delta.exchange"
    DELTA_API_URL: str = "https://api.india.delta.exchange"
    DELTA_WS_URL: str = "wss://socket.india.delta.exchange"
    DELTA_TESTNET: bool = False
    DELTA_PRODUCTION_MODE: bool = True

    # Trading Configuration
    TRADING_ENABLED: bool = True
    DEFAULT_LEVERAGE: int = 1
    MAX_POSITION_SIZE: float = 10000.0
    RISK_MANAGEMENT_ENABLED: bool = True

    # JWT Configuration
    JWT_SECRET_KEY: str = "your-super-secret-jwt-key-change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_EXPIRE_DAYS: int = 7

    # Redis Configuration
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None

    # Application Configuration - PRODUCTION MODE
    ENVIRONMENT: str = "production"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    API_V1_STR: str = "/api/v1"

    # CORS Configuration
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "https://localhost:3000",
        "http://localhost",
        "https://localhost"
    ]

    @validator("BACKEND_CORS_ORIGINS", pre=True)
    def assemble_cors_origins(cls, v):
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # WebSocket Configuration
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_RECONNECT_ATTEMPTS: int = 5
    WS_RECONNECT_DELAY: int = 5

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60

    # Security
    BCRYPT_ROUNDS: int = 12
    SESSION_EXPIRE_HOURS: int = 24

    # Monitoring & Logging
    LOG_FILE_PATH: str = "./logs/app.log"
    LOG_MAX_SIZE: str = "10MB"
    LOG_BACKUP_COUNT: int = 5
    METRICS_ENABLED: bool = True

    # Trading Configuration
    DEFAULT_LEVERAGE: int = 1
    MAX_POSITION_SIZE: float = 10000.0
    RISK_MANAGEMENT_ENABLED: bool = True
    STOP_LOSS_PERCENTAGE: float = 5.0
    TAKE_PROFIT_PERCENTAGE: float = 10.0




# Global settings instance
settings = Settings()