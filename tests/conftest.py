
"""Shared configuration for automated API integration tests."""

import os

import httpx
import pytest


BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://localhost:10000"
)


@pytest.fixture(scope="session")
def api_client():
    """Provide a reusable HTTP client for API testing."""

    with httpx.Client(
        base_url=BASE_URL,
        timeout=30.0,
        trust_env=False
    ) as client:
        yield client
