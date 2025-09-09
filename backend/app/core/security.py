"""
Security utilities for password hashing and verification.
"""
from passlib.context import CryptContext
from app.core.config import settings

# Password hashing context
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=settings.BCRYPT_ROUNDS
)


def hash_password(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def encrypt_api_credentials(api_key: str, api_secret: str) -> tuple[str, str]:
    """Encrypt API credentials for storage."""
    # TODO: Implement proper encryption using cryptography library
    # For now, we'll store them as-is (NOT RECOMMENDED FOR PRODUCTION)
    # In production, use Fernet or similar symmetric encryption
    return api_key, api_secret


def decrypt_api_credentials(encrypted_key: str, encrypted_secret: str) -> tuple[str, str]:
    """Decrypt API credentials from storage."""
    # TODO: Implement proper decryption
    # For now, return as-is since we're not encrypting yet
    return encrypted_key, encrypted_secret