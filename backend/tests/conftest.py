"""
Pytest configuration for ThemeMath backend tests.
"""
import os
import secrets

# Set test environment variables before importing app modules
os.environ.setdefault("ENCRYPTION_KEY", secrets.token_urlsafe(32))
os.environ.setdefault("SECRET_KEY", secrets.token_urlsafe(48))
os.environ.setdefault("CSRF_SECRET_KEY", secrets.token_urlsafe(32))
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("DEBUG", "true")

import pytest


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    import asyncio
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()