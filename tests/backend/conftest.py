"""
conftest.py — shared pytest fixtures for all backend tests.

Provides:
  - client: a pre-configured httpx.Client pointed at the local backend
  - unique_session: a fresh UUID string for test isolation
"""

import uuid

import httpx
import pytest

BASE_URL = "http://localhost:8000"


@pytest.fixture
def client():
    """Return a synchronous httpx.Client bound to the local FastAPI backend."""
    with httpx.Client(base_url=BASE_URL, timeout=30.0) as c:
        yield c


@pytest.fixture
def unique_session():
    """Return a fresh UUID4 string to isolate each test's conversation session."""
    return str(uuid.uuid4())
