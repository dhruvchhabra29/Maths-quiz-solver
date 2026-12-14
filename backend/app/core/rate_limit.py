"""
ThemeMath Backend - Rate Limiting

Pure Python rate limiting logic with no FastAPI dependency,
so it can be imported and tested without creating a FastAPI application.
"""
import logging
import time
from collections import defaultdict, deque
from typing import Dict

logger = logging.getLogger(__name__)

# Rate limiting stores (in production, use Redis)
_rate_limit_clients: Dict[str, deque] = defaultdict(deque)


def check_rate_limit(client_id: str, max_requests: int = 100, window_seconds: int = 60) -> bool:
    """
    Check if a client has exceeded the rate limit.

    Uses a sliding window algorithm: tracks request timestamps per client
    and rejects requests when the count within the window exceeds max_requests.

    Args:
        client_id: Unique identifier for the client (e.g., IP address).
        max_requests: Maximum requests allowed within the window.
        window_seconds: Time window in seconds.

    Returns:
        True if the request is allowed, False if rate limit is exceeded.
    """
    now = time.time()

    client_times = _rate_limit_clients[client_id]
    # Remove old entries outside the window
    while client_times and client_times[0] < now - window_seconds:
        client_times.popleft()

    if len(client_times) >= max_requests:
        return False

    client_times.append(now)
    return True


def reset_rate_limit_store() -> None:
    """Reset the rate limit store (useful for testing)."""
    _rate_limit_clients.clear()
