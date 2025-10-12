import os
from unittest.mock import AsyncMock, patch

import pytest


@pytest.fixture
def mock_env_vars():
    """Mock environment variables for testing."""
    with patch.dict(
        os.environ,
        {
            "JEWEL_API_BASE_URL": "https://test-api.jewel.com",
            "JEWEL_API_TOKEN": "test-token-12345",
        },
    ):
        yield


@pytest.fixture
def sample_game_data():
    """Sample game data for testing."""
    return [
        {
            "name": "Test Game 1",
            "platforms_meta_data": [
                {"platform": {"name": "PC"}},
                {"platform": {"name": "PlayStation 5"}},
            ],
        },
        {
            "name": "Test Game 2",
            "platforms_meta_data": [
                {"platform": {"name": "Steam"}},
                {"platform": {"name": "Epic Games Store"}},
            ],
        },
    ]


@pytest.fixture
def empty_platform_game_data():
    """Sample game data with empty platforms for testing edge cases."""
    return [{"name": "Test Game No Platforms", "platforms_meta_data": []}]


@pytest.fixture
def mock_context():
    """Mock FastMCP Context for testing."""
    context = AsyncMock()
    context.info = AsyncMock()
    context.error = AsyncMock()
    return context
