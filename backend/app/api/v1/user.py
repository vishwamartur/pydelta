"""
User profile and account management API endpoints.
"""
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.env_auth_service import get_current_user, get_delta_credentials
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()


class UserProfileResponse(BaseModel):
    """User profile response model."""
    id: int
    username: str
    email: str
    is_active: bool
    delta_account_username: Optional[str] = None
    trading_config: Dict[str, Any]


class UpdateProfileRequest(BaseModel):
    """Update profile request model."""
    email: Optional[str] = None
    risk_management_enabled: Optional[bool] = None
    max_position_size: Optional[float] = None
    notification_preferences: Optional[Dict[str, bool]] = None


class DeltaCredentialsRequest(BaseModel):
    """Delta Exchange credentials request model."""
    api_key: str = Field(..., description="Delta Exchange API key")
    api_secret: str = Field(..., description="Delta Exchange API secret")


@router.get("/profile", response_model=UserProfileResponse)
async def get_user_profile(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> UserProfileResponse:
    """Get user profile information."""
    try:
        return UserProfileResponse(
            id=current_user["id"],
            username=current_user["username"],
            email=current_user["email"],
            is_active=current_user["is_active"],
            delta_account_username=current_user.get("delta_account_username"),
            trading_config=current_user.get("trading_config", {})
        )
    except Exception as e:
        logger.error(f"Failed to get user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user profile"
        )


@router.patch("/profile")
async def update_user_profile(
    request: UpdateProfileRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Update user profile information."""
    try:
        # In environment-based auth, we can't actually update the profile
        # since it's based on environment variables
        # This endpoint exists for API compatibility
        
        logger.info(
            "Profile update requested (environment-based auth - no changes made)",
            user_id=current_user["id"],
            username=current_user["username"],
            request_data=request.dict(exclude_unset=True)
        )
        
        return {
            "message": "Profile update received (environment-based authentication)",
            "note": "Changes require updating environment variables and restarting the service"
        }
    except Exception as e:
        logger.error(f"Failed to update user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user profile"
        )


@router.get("/api-keys")
async def get_api_keys(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """Get user API keys."""
    try:
        # In environment-based auth, return the configured Delta Exchange credentials
        credentials = get_delta_credentials()
        
        if not credentials:
            return []
        
        return [
            {
                "id": 1,
                "name": "Delta Exchange Production",
                "permissions": ["trading", "read"],
                "created_at": "2024-01-01T00:00:00Z",
                "last_used": "2024-01-01T00:00:00Z",
                "is_active": True,
                "masked_key": f"{credentials['api_key'][:8]}...{credentials['api_key'][-4:]}" if credentials.get('api_key') else "Not configured"
            }
        ]
    except Exception as e:
        logger.error(f"Failed to get API keys: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get API keys"
        )


@router.post("/api-keys")
async def create_api_key(
    request: Dict[str, Any],
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Create new API key."""
    try:
        # In environment-based auth, we can't create new API keys
        # This endpoint exists for API compatibility
        
        logger.info(
            "API key creation requested (environment-based auth - not supported)",
            user_id=current_user["id"],
            username=current_user["username"],
            request_data=request
        )
        
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="API key creation not supported in environment-based authentication mode"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create API key: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create API key"
        )


@router.delete("/api-keys/{key_id}")
async def delete_api_key(
    key_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Delete API key."""
    try:
        # In environment-based auth, we can't delete API keys
        # This endpoint exists for API compatibility
        
        logger.info(
            "API key deletion requested (environment-based auth - not supported)",
            user_id=current_user["id"],
            username=current_user["username"],
            key_id=key_id
        )
        
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="API key deletion not supported in environment-based authentication mode"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete API key: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete API key"
        )


@router.post("/delta-credentials")
async def update_delta_credentials(
    request: DeltaCredentialsRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Update Delta Exchange credentials."""
    try:
        # In environment-based auth, we can't update credentials at runtime
        # This endpoint exists for API compatibility
        
        logger.info(
            "Delta credentials update requested (environment-based auth - not supported)",
            user_id=current_user["id"],
            username=current_user["username"]
        )
        
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Credential updates not supported in environment-based authentication mode. Please update environment variables and restart the service."
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update Delta credentials: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update Delta credentials"
        )
