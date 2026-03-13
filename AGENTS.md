# Agent Guidelines for Kalshi Trading Bot

## Project Overview

This is a Python WebSocket-based trading bot that interfaces with sports data providers (ESPN API initially, SportsRadar as an option) and the Kalshi trading API. The primary objective is low-latency execution of trading strategies based on real-time sports play-by-play data.

## Build, Lint, and Test Commands

### Environment Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -e .
```

### Running Tests

```bash
# Run all tests with coverage
pytest --cov=. --cov-report=term-missing

# Run all tests in verbose mode
pytest -v

# Run a single test file
pytest tests/test_websocket_client.py -v

# Run a specific test
pytest tests/test_websocket_client.py::TestClient::test_connection -v

# Run tests matching a pattern
pytest -k "websocket"

# Run with live output (no capture)
pytest -s

# Run with custom configuration
pytest -c pytest.ini
```

### Linting and Formatting

```bash
# Run ruff linter (check only)
ruff check .

# Run ruff with auto-fix
ruff check --fix .

# Run black formatter (check only)
black --check .

# Run black with auto-fix
black .

# Run mypy type checker
mypy .

# Run mypy with strict mode
mypy --strict .

# Run all formatters and linters
ruff check . && black --check . && mypy .
```

### Combined Commands

```bash
# Full pre-commit check (format, lint, type check, test)
make check

# Format and fix auto-fixable issues
make format

# Run tests with coverage report
make test-cov
```

## External Resources

### Kalshi API Documentation

- **Main docs**: https://docs.kalshi.com/
- **WebSocket Connection**: https://docs.kalshi.com/websockets/websocket-connection
- **Quick Start WebSockets**: https://docs.kalshi.com/getting_started/quick_start_websockets
- **Python SDK**: https://docs.kalshi.com/python-sdk/index

### Key WebSocket Details

| Attribute | Value |
|-----------|-------|
| Production endpoint | `wss://api.elections.kalshi.com/trade-api/ws/v2` |
| Demo endpoint | `wss://demo-api.kalshi.co/trade-api/ws/v2` |

- **Public channels** (no auth required): `ticker`, `trade`, `market_lifecycle_v2`, `multivariate`
- **Private channels** (auth required): `orderbook_delta`, `fill`, `market_positions`, `communications`, `order_group_updates`
- **Authentication**: RSA-PSS signature with API key headers

### Recommended Libraries

- **kalshi-python** (official SDK): `pip install kalshi-python`
- **pykalshi** (community, better WebSocket support): `pip install pykalshi`
- **websockets**: `pip install websockets`

## Code Style Guidelines

### Import Organization

Organize imports in the following order with blank lines between groups:

```python
# Standard library imports
import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Optional

# Third-party imports
import aiohttp
import pytest

# Local application imports
from kalshi_bot.connection import WebSocketClient
from kalshi_bot.models import Trade, Market
```

- Use absolute imports (from package.module import X) rather than relative imports (from .module import X)
- Sort imports alphabetically within each group
- Avoid wildcard imports (from module import *)

### Formatting Conventions

- **Line length**: Maximum 88 characters (matches black's default)
- **Quotes**: Use double quotes for strings; use single quotes only when string contains double quotes
- **Line endings**: Unix-style (LF)
- **Trailing whitespace**: Never
- **Blank lines**: Two blank lines between top-level definitions, one between methods in a class
- **Indentation**: 4 spaces (no tabs)

### Type Annotations

- **Mypy strictness**: Enable strict mode with `--strict`
- Use type annotations for all function signatures and variables
- Use `Optional[X]` instead of `X | None` for Python 3.9 compatibility, or use union syntax for 3.10+
- Use `typing.NamedTuple` for simple immutable data structures
- Use `dataclasses` with proper type annotations for complex data structures
- Mark async functions with `async def` and return type `Coroutine[Any, Any, ReturnType]`

### Naming Conventions

| Element | Convention | Example |
|---------|------------|---------|
| Functions | snake_case | `get_connection()`, `calculate_position_size()` |
| Classes | PascalCase | `WebSocketClient`, `TradingStrategy` |
| Constants | UPPER_SNAKE_CASE | `MAX_RECONNECT_ATTEMPTS`, `DEFAULT_TIMEOUT` |
| Instance variables | snake_case | `self.connection`, `self.is_connected` |
| Module names | snake_case | `websocket_client.py`, `trading_engine.py` |
| Private methods | prefix with underscore | `self._reconnect()`, `self._process_message()` |
| Type variables | PascalCase | `T`, `ResponseT` |

### Error Handling Patterns

```python
# Use specific exception types
class ConnectionError(Exception):
    """Raised when WebSocket connection fails."""
    pass

class RateLimitError(Exception):
    """Raised when API rate limit is exceeded."""
    pass

# Handle errors with context
try:
    await client.connect()
except ConnectionError as e:
    logger.error(f"Failed to connect: {e}")
    await self._reconnect()
except TimeoutError as e:
    logger.warning(f"Connection timeout: {e}")
    raise
except Exception as e:
    logger.exception(f"Unexpected error during connection: {e}")
    raise
```

- Never catch bare `Exception` unless re-raising with context
- Use custom exception classes for project-specific errors
- Log errors before re-raising or handling
- Use `logger.exception()` for caught exceptions to preserve stack trace

### Async/Await Patterns for WebSocket Code

```python
# Prefer async context managers
async with WebSocketClient(url) as client:
    await client.send_message({"type": "subscribe", "channel": "trades"})

# Use proper task management for concurrent operations
async def run_multiple_streams(self):
    tasks = [
        self._listen_to_kalshi(),
        self._listen_to_espn(),
        self._process_trades(),
    ]
    done, pending = await asyncio.wait(
        tasks,
        return_when=asyncio.FIRST_COMPLETED
    )
    for task in pending:
        task.cancel()

# Use semaphores for rate limiting
semaphore = asyncio.Semaphore(10)

async def make_request(self, url: str) -> dict:
    async with semaphore:
        await self._rate_limiter.acquire()
        return await self._fetch(url)
```

- Always handle task cancellation properly
- Use `asyncio.wait()` or `asyncio.gather()` for concurrent async operations
- Implement proper backoff for reconnection attempts
- Use `asyncio.timeout()` for operations that may hang

### Logging Conventions

```python
import logging

logger = logging.getLogger(__name__)

# Use appropriate log levels
logger.debug("Connection state: %s", state)
logger.info("Connected to %s", url)
logger.warning("Rate limit approaching: %d requests remaining", remaining)
logger.error("Failed to place order: %s", error)
logger.exception("Unexpected error in event loop")
```

- Use `logger.getLogger(__name__)` in each module
- Use f-strings only for complex string construction; prefer %-formatting for simple messages
- Use `logger.exception()` when logging errors to include stack traces
- Include relevant context (URLs, IDs, counts) in log messages

## Architecture Notes

### WebSocket Handler Design

Keep WebSocket handlers lightweight and non-blocking:

```python
# Good: Minimal processing in handler
async def on_message(self, message: str) -> None:
    data = json.loads(message)
    asyncio.create_task(self._process_message(data))  # Offload processing

# Bad: Heavy processing in handler blocks the connection
async def on_message(self, message: str) -> None:
    data = json.loads(message)
    await self._heavy_processing(data)  # Blocks!
```

### Separation of Concerns

Maintain clear boundaries between layers:

| Layer | Responsibility | Examples |
|-------|----------------|----------|
| Data Ingestion | Receive and parse external data | `ESPNClient`, `KalshiWebSocket` |
| Data Processing | Transform and enrich data | `PlayProcessor`, `MarketAnalyzer` |
| Strategy | Make trading decisions | `TradingStrategy`, `SignalGenerator` |
| Execution | Place and manage orders | `OrderExecutor`, `PositionManager` |

### Connection Handling

Implement robust connection management:

```python
class ConnectionManager:
    MAX_RECONNECT_ATTEMPTS = 5
    RECONNECT_BASE_DELAY = 1.0  # seconds
    RECONNECT_MAX_DELAY = 60.0  # seconds

    async def connect(self) -> None:
        for attempt in range(self.MAX_RECONNECT_ATTEMPTS):
            try:
                await self._establish_connection()
                return
            except ConnectionError:
                delay = min(
                    self.RECONNECT_BASE_DELAY * (2 ** attempt),
                    self.RECONNECT_MAX_DELAY
                )
                logger.warning(f"Reconnect attempt {attempt + 1}, waiting {delay}s")
                await asyncio.sleep(delay)
        raise ConnectionError("Max reconnection attempts exceeded")
```

### Rate Limiting

Implement proper rate limiting for all external APIs:

```python
class RateLimiter:
    def __init__(self, max_requests: int, time_window: float) -> None:
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests: list[float] = []

    async def acquire(self) -> None:
        now = time.monotonic()
        self.requests = [t for t in self.requests if now - t < self.time_window]
        if len(self.requests) >= self.max_requests:
            sleep_time = self.time_window - (now - self.requests[0])
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
        self.requests.append(now)
```

### Disconnection Handling

Handle disconnections gracefully:

```python
async def on_close(self, was_clean: bool, code: int, reason: str) -> None:
    logger.warning(f"WebSocket closed: code={code}, reason={reason}, clean={was_clean}")
    if not was_clean:
        await self._handle_unexpected_disconnect()

async def _handle_unexpected_disconnect(self) -> None:
    logger.info("Attempting to reconnect...")
    await self._connection_manager.reconnect()
    await self._resubscribe_to_channels()
```

## Project Structure

```
kalshi_bot/
├── __init__.py
├── main.py                 # Application entry point
├── config.py               # Configuration management
├── connection/
│   ├── __init__.py
│   ├── websocket_client.py # Base WebSocket client
│   └── connection_manager.py
├── data/
│   ├── __init__.py
│   ├── espn_client.py      # ESPN API client
│   └── kalshi_client.py    # Kalshi API client
├── trading/
│   ├── __init__.py
│   ├── strategy.py         # Trading strategy logic
│   └── executor.py         # Order execution
├── models/
│   ├── __init__.py
│   ├── events.py           # Sports event models
│   └── trading.py          # Trading models
└── utils/
    ├── __init__.py
    ├── logging.py          # Logging setup
    └── rate_limiter.py     # Rate limiting utility
```

## Testing Guidelines

- Name test files as `test_<module>.py`
- Name test classes as `Test<ClassName>`
- Name test functions as `test_<description>`
- Use pytest fixtures for shared setup
- Mock external services (ESPN, Kalshi) in unit tests
- Use integration tests for actual WebSocket behavior with test servers
- Aim for >80% code coverage on critical paths

## Dependencies

Key dependencies (add to pyproject.toml):

- `websockets` - WebSocket client implementation
- `aiohttp` - HTTP client for REST APIs
- `pytest` - Testing framework
- `pytest-asyncio` - Async test support
- `pytest-cov` - Coverage reporting
- `ruff` - Linting
- `black` - Formatting
- `mypy` - Type checking
- `pydantic` - Data validation (optional, for complex models)