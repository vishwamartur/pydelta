"""
Simple trading API endpoints using environment-based authentication.
"""
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.env_auth_service import (
    get_current_user,
    get_delta_credentials,
    validate_trading_access,
    get_trading_config
)
from app.services.delta_exchange_service import DeltaExchangeService
from app.services.delta_client import DeltaExchangeClient
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()


# Pydantic models for request/response
class OrderRequest(BaseModel):
    symbol: str
    side: str  # "buy" or "sell"
    order_type: str  # "market" or "limit"
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: Optional[str] = "GTC"
    reduce_only: Optional[bool] = False
    post_only: Optional[bool] = False


class OrderResponse(BaseModel):
    order_id: str
    status: str
    symbol: str
    side: str
    quantity: float
    price: Optional[float]
    filled_quantity: float
    remaining_quantity: float
    created_at: str


class PositionResponse(BaseModel):
    symbol: str
    size: float
    entry_price: float
    mark_price: float
    unrealized_pnl: float
    leverage: int


class BalanceResponse(BaseModel):
    currency: str
    available_balance: float
    total_balance: float
    reserved_balance: float


@router.get("/config")
async def get_trading_config_endpoint(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get trading configuration."""
    try:
        config = get_trading_config()
        credentials_configured = bool(get_delta_credentials())
        
        return {
            "trading_enabled": config["trading_enabled"],
            "credentials_configured": credentials_configured,
            "default_leverage": config["default_leverage"],
            "max_position_size": config["max_position_size"],
            "risk_management_enabled": config["risk_management_enabled"],
            "user": {
                "id": current_user["id"],
                "username": current_user["username"]
            }
        }
    except Exception as e:
        logger.error(f"Failed to get trading config: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get trading configuration"
        )


@router.get("/account/balance")
async def get_account_balance(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[BalanceResponse]:
    """Get account balance from Delta Exchange."""
    try:
        if not validate_trading_access():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Trading access not configured"
            )
        
        credentials = get_delta_credentials()
        delta_service = DeltaExchangeService(
            api_key=credentials["api_key"],
            api_secret=credentials["api_secret"]
        )
        
        # Get balance from Delta Exchange
        balance_data = await delta_service.get_account_balance()
        
        balances = []
        for balance in balance_data.get("result", []):
            # Handle nested asset structure from Delta Exchange API
            asset_info = balance.get("asset", {})
            currency = asset_info.get("symbol", "UNKNOWN") if isinstance(asset_info, dict) else str(asset_info)

            balances.append(BalanceResponse(
                currency=currency,
                available_balance=float(balance.get("available_balance", 0)),
                total_balance=float(balance.get("balance", 0)),
                reserved_balance=float(balance.get("reserved_balance", 0))
            ))
        
        return balances
        
    except Exception as e:
        logger.error(f"Failed to get account balance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get account balance: {str(e)}"
        )


@router.get("/positions")
async def get_positions(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[PositionResponse]:
    """Get current positions from Delta Exchange."""
    try:
        if not validate_trading_access():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Trading access not configured"
            )

        credentials = get_delta_credentials()

        # Use the fixed DeltaExchangeClient instead of DeltaExchangeService
        async with DeltaExchangeClient(
            api_key=credentials["api_key"],
            api_secret=credentials["api_secret"]
        ) as delta_client:
            # Get positions from Delta Exchange with the fixed client
            positions_data = await delta_client.get_positions()

        positions = []
        for position in positions_data:
            if float(position.get("size", 0)) != 0:  # Only return non-zero positions
                positions.append(PositionResponse(
                    symbol=position.get("product", {}).get("symbol", "UNKNOWN"),
                    size=float(position.get("size", 0)),
                    entry_price=float(position.get("entry_price", 0) or 0),
                    mark_price=float(position.get("mark_price", 0) or 0),
                    unrealized_pnl=float(position.get("unrealized_pnl", 0) or 0),
                    leverage=int(position.get("leverage", 1) or 1)
                ))

        return positions

    except Exception as e:
        logger.error(f"Failed to get positions: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get positions: {str(e)}"
        )


@router.post("/orders", response_model=OrderResponse)
async def place_order(
    order: OrderRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> OrderResponse:
    """Place a new order on Delta Exchange."""
    try:
        if not validate_trading_access():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Trading access not configured"
            )
        
        credentials = get_delta_credentials()
        delta_service = DeltaExchangeService(
            api_key=credentials["api_key"],
            api_secret=credentials["api_secret"]
        )
        
        # Validate order parameters
        if order.order_type == "limit" and not order.price:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Price is required for limit orders"
            )
        
        # Place order on Delta Exchange
        order_data = await delta_service.place_order(
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            quantity=order.quantity,
            price=order.price,
            stop_price=order.stop_price,
            time_in_force=order.time_in_force,
            reduce_only=order.reduce_only,
            post_only=order.post_only
        )
        
        result = order_data.get("result", {})
        
        return OrderResponse(
            order_id=str(result["id"]),
            status=result["state"],
            symbol=result["product"]["symbol"],
            side=result["side"],
            quantity=float(result["size"]),
            price=float(result["limit_price"]) if result.get("limit_price") else None,
            filled_quantity=float(result["filled_size"]),
            remaining_quantity=float(result["unfilled_size"]),
            created_at=result["created_at"]
        )
        
    except Exception as e:
        logger.error(f"Failed to place order: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to place order: {str(e)}"
        )


@router.get("/orders")
async def get_orders(
    symbol: Optional[str] = None,
    status_filter: Optional[str] = None,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[OrderResponse]:
    """Get orders from Delta Exchange."""
    try:
        if not validate_trading_access():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Trading access not configured"
            )
        
        credentials = get_delta_credentials()
        delta_service = DeltaExchangeService(
            api_key=credentials["api_key"],
            api_secret=credentials["api_secret"]
        )
        
        # Get orders from Delta Exchange
        orders_data = await delta_service.get_orders(
            symbol=symbol,
            status=status_filter
        )
        
        orders = []
        for order in orders_data.get("result", []):
            orders.append(OrderResponse(
                order_id=str(order["id"]),
                status=order["state"],
                symbol=order["product"]["symbol"],
                side=order["side"],
                quantity=float(order["size"]),
                price=float(order["limit_price"]) if order.get("limit_price") else None,
                filled_quantity=float(order["filled_size"]),
                remaining_quantity=float(order["unfilled_size"]),
                created_at=order["created_at"]
            ))
        
        return orders
        
    except Exception as e:
        logger.error(f"Failed to get orders: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get orders: {str(e)}"
        )


@router.delete("/orders/{order_id}")
async def cancel_order(
    order_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Cancel an order on Delta Exchange."""
    try:
        if not validate_trading_access():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Trading access not configured"
            )
        
        credentials = get_delta_credentials()
        delta_service = DeltaExchangeService(
            api_key=credentials["api_key"],
            api_secret=credentials["api_secret"]
        )
        
        # Cancel order on Delta Exchange
        result = await delta_service.cancel_order(order_id)
        
        return {
            "message": "Order cancelled successfully",
            "order_id": order_id,
            "status": result.get("result", {}).get("state", "cancelled")
        }
        
    except Exception as e:
        logger.error(f"Failed to cancel order: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel order: {str(e)}"
        )
