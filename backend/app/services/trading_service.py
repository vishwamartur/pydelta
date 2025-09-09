"""
Trading service for managing orders and positions.
"""
from typing import Dict, Any, List, Optional
from decimal import Decimal
from sqlalchemy.orm import Session
import uuid

from app.core.logging import LoggerMixin
from app.core.exceptions import TradingException, ValidationException
from app.core.security import decrypt_api_credentials
from app.db.models import User, Order, Position, Trade, OrderSide, OrderType, OrderStatus
from app.services.delta_client import DeltaExchangeClient


class TradingService(LoggerMixin):
    """Service for trading operations."""

    def __init__(self, db: Session):
        self.db = db

    async def _get_delta_client(self, user: User) -> DeltaExchangeClient:
        """Get Delta Exchange client for user."""
        if not user.delta_api_key or not user.delta_api_secret:
            raise TradingException("Delta Exchange API credentials not configured")

        api_key, api_secret = decrypt_api_credentials(
            user.delta_api_key,
            user.delta_api_secret
        )

        return DeltaExchangeClient(api_key=api_key, api_secret=api_secret)

    async def place_order(
        self,
        user: User,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        time_in_force: str = "GTC",
        reduce_only: bool = False,
        post_only: bool = False
    ) -> Order:
        """Place a new order."""
        try:
            # Validate order parameters
            self._validate_order_params(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price
            )

            # Check risk management
            if user.risk_management_enabled:
                await self._check_risk_limits(user, symbol, quantity, price)

            # Generate client order ID
            client_order_id = str(uuid.uuid4())

            # Create order in database
            order = Order(
                user_id=user.id,
                symbol=symbol,
                side=OrderSide(side.lower()),
                type=OrderType(order_type.lower()),
                quantity=quantity,
                remaining_quantity=quantity,
                price=price,
                stop_price=stop_price,
                client_order_id=client_order_id,
                time_in_force=time_in_force,
                reduce_only=reduce_only,
                post_only=post_only,
                status=OrderStatus.PENDING
            )

            self.db.add(order)
            self.db.commit()
            self.db.refresh(order)

            # Place order on Delta Exchange
            async with await self._get_delta_client(user) as client:
                # Get product ID for symbol
                product = await client.get_product_by_symbol(symbol)
                if not product:
                    raise TradingException(f"Product not found for symbol: {symbol}")

                # Place order
                delta_order = await client.place_order(
                    product_id=product["id"],
                    side=side.lower(),
                    size=str(quantity),
                    order_type=order_type.lower(),
                    price=str(price) if price else None,
                    stop_price=str(stop_price) if stop_price else None,
                    time_in_force=time_in_force.lower(),
                    reduce_only=reduce_only,
                    post_only=post_only,
                    client_order_id=client_order_id
                )

                # Update order with Delta Exchange ID
                order.delta_order_id = str(delta_order.get("id"))
                order.status = OrderStatus(delta_order.get("state", "open"))

                self.db.commit()
                self.db.refresh(order)

                self.logger.info(
                    f"Order placed successfully",
                    user_id=user.id,
                    order_id=order.id,
                    delta_order_id=order.delta_order_id,
                    symbol=symbol,
                    side=side,
                    quantity=str(quantity)
                )

                return order

        except Exception as e:
            self.db.rollback()
            if isinstance(e, (TradingException, ValidationException)):
                raise
            else:
                self.logger.error(f"Failed to place order: {str(e)}", exc_info=True)
                raise TradingException(f"Failed to place order: {str(e)}")

    async def cancel_order(self, user: User, order_id: int) -> Order:
        """Cancel an existing order."""
        try:
            # Get order from database
            order = self.db.query(Order).filter(
                Order.id == order_id,
                Order.user_id == user.id
            ).first()

            if not order:
                raise TradingException("Order not found")

            if order.status in [OrderStatus.FILLED, OrderStatus.CANCELLED]:
                raise TradingException(f"Cannot cancel order with status: {order.status}")

            # Cancel order on Delta Exchange
            async with await self._get_delta_client(user) as client:
                await client.cancel_order(order.delta_order_id)

            # Update order status
            order.status = OrderStatus.CANCELLED
            order.cancelled_at = self.db.execute("SELECT NOW()").scalar()

            self.db.commit()
            self.db.refresh(order)

            self.logger.info(
                f"Order cancelled successfully",
                user_id=user.id,
                order_id=order.id,
                delta_order_id=order.delta_order_id
            )

            return order

        except Exception as e:
            self.db.rollback()
            if isinstance(e, TradingException):
                raise
            else:
                self.logger.error(f"Failed to cancel order: {str(e)}", exc_info=True)
                raise TradingException(f"Failed to cancel order: {str(e)}")

    def _validate_order_params(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None
    ) -> None:
        """Validate order parameters."""
        # Validate side
        if side.lower() not in ["buy", "sell"]:
            raise ValidationException("Invalid order side. Must be 'buy' or 'sell'")

        # Validate order type
        valid_types = ["market", "limit", "stop", "stop_limit"]
        if order_type.lower() not in valid_types:
            raise ValidationException(f"Invalid order type. Must be one of: {valid_types}")

        # Validate quantity
        if quantity <= 0:
            raise ValidationException("Quantity must be greater than 0")

        # Validate price for limit orders
        if order_type.lower() in ["limit", "stop_limit"] and not price:
            raise ValidationException("Price is required for limit orders")

        # Validate stop price for stop orders
        if order_type.lower() in ["stop", "stop_limit"] and not stop_price:
            raise ValidationException("Stop price is required for stop orders")

        # Validate price values
        if price and price <= 0:
            raise ValidationException("Price must be greater than 0")

        if stop_price and stop_price <= 0:
            raise ValidationException("Stop price must be greater than 0")

    async def _check_risk_limits(
        self,
        user: User,
        symbol: str,
        quantity: Decimal,
        price: Optional[Decimal]
    ) -> None:
        """Check risk management limits."""
        # Check maximum position size
        if quantity > user.max_position_size:
            raise TradingException(
                f"Order quantity {quantity} exceeds maximum position size {user.max_position_size}"
            )

        # TODO: Add more risk checks
        # - Check available balance
        # - Check existing position size
        # - Check daily loss limits
        # - Check correlation limits