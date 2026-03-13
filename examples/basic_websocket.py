"""
Basic Kalshi WebSocket Example

This script demonstrates how to:
1. Connect to the Kalshi WebSocket API (demo endpoint)
2. Subscribe to a public channel (ticker)
3. Receive and print messages for 30 seconds
4. Use proper async/await patterns
5. Handle connections cleanly with context managers
6. Implement basic error handling

Run with: python examples/basic_websocket.py
Requires: pip install websockets
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta

import websockets

# Configure logging to see what's happening
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Kalshi WebSocket endpoints
KALSHI_DEMO_WS = "wss://api.elections.kalshi.com/trade-api/ws/v2"

# Duration to run the example
RUN_DURATION_SECONDS = 30


async def connect_and_subscribe():
    """
    Main function that demonstrates WebSocket connection and subscription.
    
    Uses a context manager (async with) for clean connection handling.
    The connection will automatically close when exiting the block.
    """
    logger.info(f"Connecting to {KALSHI_DEMO_WS} (production endpoint)")
    
    async with websockets.connect(KALSHI_DEMO_WS) as websocket:
        logger.info("Connected! Sending subscription request...")
        
        # Subscribe to the 'ticker' channel for market ticker updates
        # The ticker channel provides real-time price updates for markets
        subscribe_message = {
            "id": 1,
            "cmd": "subscribe",
            "params": {
                "channels": ["ticker"],
                "market_ticker": "*"
            }
        }
        
        await websocket.send(json.dumps(subscribe_message))
        logger.info(f"Subscribed to ticker channel: {subscribe_message}")
        
        # Calculate when to stop listening
        end_time = datetime.now() + timedelta(seconds=RUN_DURATION_SECONDS)
        
        # Listen for messages
        logger.info(f"Listening for {RUN_DURATION_SECONDS} seconds...")
        
        try:
            while datetime.now() < end_time:
                try:
                    # Wait for the next message with a timeout
                    # This allows us to check our loop condition periodically
                    message = await asyncio.wait_for(
                        websocket.recv(),
                        timeout=1.0  # Check every second if we should continue
                    )
                    
                    # Parse and log the message
                    data = json.loads(message)
                    logger.info(f"Received: {json.dumps(data, indent=2)}")
                    
                except asyncio.TimeoutError:
                    # This is normal - just means no message received in 1 second
                    # We check our loop condition and continue
                    continue
                    
        except websockets.exceptions.ConnectionClosed as e:
            # Handle connection closing gracefully
            logger.warning(f"Connection closed: code={e.code}, reason={e.reason}")
        except Exception as e:
            # Catch any unexpected errors
            logger.exception(f"Error during WebSocket communication: {e}")
            raise
    
    # Connection automatically closed by context manager
    logger.info("Connection closed cleanly")


async def main():
    """
    Entry point with error handling.
    
    Wraps the main logic in try/except to handle any errors gracefully.
    """
    logger.info("=" * 50)
    logger.info("Kalshi WebSocket Basic Example")
    logger.info("=" * 50)
    
    try:
        await connect_and_subscribe()
    except websockets.exceptions.InvalidURI as e:
        logger.error(f"Invalid WebSocket URI: {e}")
    except websockets.exceptions.ConnectionClosedError as e:
        logger.error(f"Connection failed: {e}")
    except KeyboardInterrupt:
        # Handle Ctrl+C gracefully
        logger.info("Interrupted by user")
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")
    
    logger.info("Example completed!")


# Standard Python entry point
if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
