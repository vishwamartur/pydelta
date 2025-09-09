#!/usr/bin/env python3
"""
Test script for real-time data flow.
This script tests the complete WebSocket data flow from Delta Exchange to frontend.
"""
import asyncio
import json
import websockets
import logging
from datetime import datetime
from typing import Dict, Any

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RealtimeFlowTester:
    """Test the real-time data flow."""

    def __init__(self, ws_url: str = "ws://localhost:8000/ws", test_token: str = None):
        self.ws_url = ws_url
        self.test_token = test_token
        self.websocket = None
        self.received_messages = []
        self.test_symbols = ["BTCUSDT", "ETHUSDT"]

    async def connect(self) -> bool:
        """Connect to the WebSocket server."""
        try:
            if not self.test_token:
                logger.error("No test token provided")
                return False

            ws_endpoint = f"{self.ws_url}?token={self.test_token}"
            self.websocket = await websockets.connect(ws_endpoint)
            logger.info("Connected to WebSocket server")
            return True

        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            return False

    async def disconnect(self):
        """Disconnect from the WebSocket server."""
        if self.websocket:
            await self.websocket.close()
            logger.info("Disconnected from WebSocket server")

    async def send_message(self, message: Dict[str, Any]):
        """Send a message to the WebSocket server."""
        if self.websocket:
            await self.websocket.send(json.dumps(message))
            logger.info(f"Sent message: {message['type']}")

    async def receive_messages(self):
        """Receive messages from the WebSocket server."""
        try:
            async for message in self.websocket:
                data = json.loads(message)
                self.received_messages.append({
                    "timestamp": datetime.now().isoformat(),
                    "data": data
                })
                logger.info(f"Received: {data['type']} - {data.get('data', {}).get('symbol', 'N/A')}")

        except websockets.exceptions.ConnectionClosed:
            logger.info("WebSocket connection closed")
        except Exception as e:
            logger.error(f"Error receiving messages: {e}")

    async def test_ping_pong(self):
        """Test ping-pong functionality."""
        logger.info("Testing ping-pong...")
        
        await self.send_message({"type": "ping"})
        
        # Wait for pong response
        await asyncio.sleep(1)
        
        pong_received = any(
            msg["data"]["type"] == "pong" 
            for msg in self.received_messages
        )
        
        if pong_received:
            logger.info("✓ Ping-pong test passed")
        else:
            logger.error("✗ Ping-pong test failed")

    async def test_subscription(self, symbol: str):
        """Test symbol subscription."""
        logger.info(f"Testing subscription to {symbol}...")
        
        # Subscribe to symbol
        await self.send_message({
            "type": "subscribe",
            "data": {"symbol": symbol}
        })
        
        # Wait for confirmation and data
        await asyncio.sleep(3)
        
        # Check for subscription confirmation
        confirmation_received = any(
            msg["data"]["type"] == "subscription_confirmed" and
            msg["data"]["data"]["symbol"] == symbol
            for msg in self.received_messages
        )
        
        # Check for ticker data
        ticker_received = any(
            msg["data"]["type"] == "ticker_update" and
            msg["data"]["data"]["symbol"] == symbol
            for msg in self.received_messages
        )
        
        # Check for orderbook data
        orderbook_received = any(
            msg["data"]["type"] == "orderbook_update" and
            msg["data"]["data"]["symbol"] == symbol
            for msg in self.received_messages
        )
        
        if confirmation_received:
            logger.info(f"✓ Subscription confirmation received for {symbol}")
        else:
            logger.error(f"✗ Subscription confirmation not received for {symbol}")
        
        if ticker_received:
            logger.info(f"✓ Ticker data received for {symbol}")
        else:
            logger.warning(f"⚠ Ticker data not received for {symbol}")
        
        if orderbook_received:
            logger.info(f"✓ Orderbook data received for {symbol}")
        else:
            logger.warning(f"⚠ Orderbook data not received for {symbol}")

    async def test_unsubscription(self, symbol: str):
        """Test symbol unsubscription."""
        logger.info(f"Testing unsubscription from {symbol}...")
        
        # Unsubscribe from symbol
        await self.send_message({
            "type": "unsubscribe",
            "data": {"symbol": symbol}
        })
        
        # Wait for confirmation
        await asyncio.sleep(2)
        
        # Check for unsubscription confirmation
        confirmation_received = any(
            msg["data"]["type"] == "unsubscription_confirmed" and
            msg["data"]["data"]["symbol"] == symbol
            for msg in self.received_messages
        )
        
        if confirmation_received:
            logger.info(f"✓ Unsubscription confirmation received for {symbol}")
        else:
            logger.error(f"✗ Unsubscription confirmation not received for {symbol}")

    async def test_data_flow(self):
        """Test the complete data flow."""
        logger.info("Starting real-time data flow test...")
        
        # Start message receiver
        receive_task = asyncio.create_task(self.receive_messages())
        
        try:
            # Test ping-pong
            await self.test_ping_pong()
            await asyncio.sleep(1)
            
            # Test subscriptions
            for symbol in self.test_symbols:
                await self.test_subscription(symbol)
                await asyncio.sleep(2)
            
            # Wait for more data
            logger.info("Waiting for real-time data...")
            await asyncio.sleep(10)
            
            # Test unsubscriptions
            for symbol in self.test_symbols:
                await self.test_unsubscription(symbol)
                await asyncio.sleep(1)
            
            # Final wait
            await asyncio.sleep(2)
            
        finally:
            receive_task.cancel()
            try:
                await receive_task
            except asyncio.CancelledError:
                pass

    def print_summary(self):
        """Print test summary."""
        logger.info("\n" + "="*50)
        logger.info("TEST SUMMARY")
        logger.info("="*50)
        
        message_types = {}
        for msg in self.received_messages:
            msg_type = msg["data"]["type"]
            message_types[msg_type] = message_types.get(msg_type, 0) + 1
        
        logger.info(f"Total messages received: {len(self.received_messages)}")
        logger.info("Message types:")
        for msg_type, count in message_types.items():
            logger.info(f"  {msg_type}: {count}")
        
        # Check for expected message types
        expected_types = ["pong", "subscription_confirmed", "ticker_update", "orderbook_update"]
        missing_types = [t for t in expected_types if t not in message_types]
        
        if missing_types:
            logger.warning(f"Missing message types: {missing_types}")
        else:
            logger.info("✓ All expected message types received")

    async def run_test(self):
        """Run the complete test suite."""
        try:
            if not await self.connect():
                return False
            
            await self.test_data_flow()
            self.print_summary()
            
            return True
            
        except Exception as e:
            logger.error(f"Test failed: {e}")
            return False
        
        finally:
            await self.disconnect()


async def main():
    """Main test function."""
    # You would need to provide a valid JWT token for testing
    test_token = "your_test_jwt_token_here"
    
    if test_token == "your_test_jwt_token_here":
        logger.error("Please provide a valid JWT token for testing")
        logger.info("You can get a token by logging in through the API")
        return
    
    tester = RealtimeFlowTester(test_token=test_token)
    success = await tester.run_test()
    
    if success:
        logger.info("✓ Real-time data flow test completed successfully")
    else:
        logger.error("✗ Real-time data flow test failed")


if __name__ == "__main__":
    asyncio.run(main())
