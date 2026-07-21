"""Test configuration.

Sets up environment variables for tests so that config validation passes
without needing a real production SECRET_KEY.
"""
from __future__ import annotations

import os

# Must be set before ANY other imports to ensure Settings() gets the right values
os.environ.setdefault("SECRET_KEY", "test-secret-key-that-is-at-least-32-chars-long!")
os.environ.setdefault("CACHE_BACKEND", "redis")
os.environ.setdefault("CACHE_TTL_SECONDS", "300")
os.environ.setdefault("CACHE_SIMILARITY_THRESHOLD", "0.87")

import pytest


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"
