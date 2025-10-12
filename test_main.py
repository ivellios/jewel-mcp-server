import os
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from main import (
    JEWEL_API_BASE,
    JEWEL_API_TOKEN,
    USER_AGENT,
    make_jewel_request,
    normalize_query,
)

# Import the decorated function and extract the underlying function
from main import search_game as search_game_tool

search_game = search_game_tool.fn


class TestMakeJewelRequest:
    """Test the make_jewel_request function."""

    @pytest.mark.asyncio
    async def test_successful_request(self, mock_context):
        """Test successful API request."""
        mock_response_data = {"games": ["test_game"]}

        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_response_data
            mock_response.raise_for_status.return_value = None

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            result = await make_jewel_request(
                "https://test-api.com/games", mock_context
            )

            assert result == mock_response_data
            mock_client.return_value.__aenter__.return_value.get.assert_called_once()

    @pytest.mark.asyncio
    async def test_request_with_correct_headers(self, mock_context):
        """Test that request includes correct headers."""
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = {}
            mock_response.raise_for_status.return_value = None

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            await make_jewel_request("https://test-api.com/games", mock_context)

            call_args = mock_client.return_value.__aenter__.return_value.get.call_args
            headers = call_args[1]["headers"]

            assert headers["User-Agent"] == USER_AGENT
            assert headers["Accept"] == "application/json"
            assert headers["Authorization"] == f"Bearer {JEWEL_API_TOKEN}"

    @pytest.mark.asyncio
    async def test_request_timeout(self, mock_context):
        """Test that request includes proper timeout."""
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = {}
            mock_response.raise_for_status.return_value = None

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            await make_jewel_request("https://test-api.com/games", mock_context)

            call_args = mock_client.return_value.__aenter__.return_value.get.call_args
            assert call_args[1]["timeout"] == 30.0

    @pytest.mark.asyncio
    async def test_http_error(self, mock_context):
        """Test handling of HTTP errors."""
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
                "Not found", request=MagicMock(), response=MagicMock()
            )

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            with pytest.raises(RuntimeError):
                await make_jewel_request("https://test-api.com/games", mock_context)

    @pytest.mark.asyncio
    async def test_connection_error(self, mock_context):
        """Test handling of connection errors."""
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=httpx.ConnectError("Connection failed")
            )

            with pytest.raises(RuntimeError):
                await make_jewel_request("https://test-api.com/games", mock_context)

    @pytest.mark.asyncio
    async def test_timeout_error(self, mock_context):
        """Test handling of timeout errors."""
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=httpx.TimeoutException("Request timeout")
            )

            with pytest.raises(RuntimeError):
                await make_jewel_request("https://test-api.com/games", mock_context)


class TestNormalizeQuery:
    """Test the normalize_query function."""

    @pytest.mark.asyncio
    async def test_single_word_query(self):
        """Test single word query remains unchanged."""
        result = await normalize_query("witcher")
        assert result == ["witcher"]

    @pytest.mark.asyncio
    async def test_two_words_query(self):
        """Test two words query remains unchanged."""
        result = await normalize_query("witcher 3")
        assert result == ["witcher 3"]

    @pytest.mark.asyncio
    async def test_multiple_words_filtering(self):
        """Test filtering of short words in queries with >2 words."""
        result = await normalize_query("the witcher 2")
        # "the" (3 chars) should be filtered out, only "witcher" remains
        assert result == ["witcher"]

    @pytest.mark.asyncio
    async def test_comma_separated_games(self):
        """Test comma-separated game queries."""
        result = await normalize_query("witcher,cyberpunk,the abyss")
        expected = ["witcher", "cyberpunk", "the abyss"]
        assert set(result) == set(expected)

    @pytest.mark.asyncio
    async def test_complex_example_from_docstring(self):
        """Test the complex example from the docstring."""
        result = await normalize_query("the witcher 2,cyberpunk,the witcher 3")
        # Should filter out "the" and "2", "3" and deduplicate "witcher"
        expected = ["witcher", "cyberpunk"]
        assert set(result) == set(expected)

    @pytest.mark.asyncio
    async def test_lego_example_from_docstring(self):
        """Test the LEGO example from the docstring."""
        result = await normalize_query("LEGO The Skywalkers Saga,PEAK")
        # "The" (3 chars) should be filtered out
        expected = ["LEGO", "Skywalkers", "Saga", "PEAK"]
        assert set(result) == set(expected)

    @pytest.mark.asyncio
    async def test_whitespace_handling(self):
        """Test that whitespace is properly handled."""
        result = await normalize_query("  witcher  ,  cyberpunk  ")
        expected = ["witcher", "cyberpunk"]
        assert set(result) == set(expected)

    @pytest.mark.asyncio
    async def test_deduplication(self):
        """Test that duplicate keywords are removed."""
        result = await normalize_query("witcher,witcher")
        assert result == ["witcher"]


class TestSearchGame:
    """Test the search_game MCP tool function."""

    @pytest.mark.asyncio
    async def test_single_game_search_success(self, mock_context):
        """Test searching for a single game successfully."""
        mock_games_data = [
            {
                "name": "Cyberpunk 2077",
                "platforms_meta_data": [
                    {"platform": {"name": "PC"}},
                    {"platform": {"name": "PlayStation 5"}},
                ],
            }
        ]

        with patch("main.make_jewel_request", return_value=mock_games_data):
            result = await search_game("Cyberpunk 2077", mock_context)

            assert "Cyberpunk 2077" in str(result)
            assert "PC" in str(result)
            assert "PlayStation 5" in str(result)

    @pytest.mark.asyncio
    async def test_multiple_games_search_success(self, mock_context):
        """Test searching for multiple games successfully."""
        mock_games_data = [
            {
                "name": "Cyberpunk 2077",
                "platforms_meta_data": [{"platform": {"name": "PC"}}],
            },
            {
                "name": "The Witcher 3",
                "platforms_meta_data": [{"platform": {"name": "Steam"}}],
            },
        ]

        with patch("main.make_jewel_request", return_value=mock_games_data):
            result = await search_game("Cyberpunk 2077, Witcher 3", mock_context)

            assert "Cyberpunk 2077" in str(result)
            assert "The Witcher 3" in str(result)
            assert "PC" in str(result)
            assert "Steam" in str(result)

    @pytest.mark.asyncio
    async def test_search_query_normalization(self, mock_context):
        """Test that search query is properly normalized."""
        with patch("main.make_jewel_request", return_value=[]) as mock_request:
            await search_game("the witcher 2,cyberpunk,the witcher 3", mock_context)

            # Verify the API was called with normalized and deduplicated query
            call_args = mock_request.call_args[0]
            # Should contain "witcher" and "cyberpunk" after filtering and deduplication
            # Order may vary due to set() usage in normalize_query
            url = call_args[0]
            assert f"{JEWEL_API_BASE}/games/?search=" in url
            search_params = url.split("search=")[1]
            keywords = search_params.split(",")
            assert set(keywords) == {"witcher", "cyberpunk"}

    @pytest.mark.asyncio
    async def test_search_api_failure(self, mock_context):
        """Test handling when API request fails."""
        with patch("httpx.AsyncClient.get", side_effect=httpx.ConnectError):
            result = await search_game("Some Game", mock_context)

            assert "Failed to make request" in result

    @pytest.mark.asyncio
    async def test_empty_games_result(self, mock_context):
        """Test handling when no games are found."""
        with patch("main.make_jewel_request", return_value=[]):
            result = await search_game("Nonexistent Game", mock_context)
            assert result == []

    @pytest.mark.asyncio
    async def test_correct_api_url_construction(self, mock_context):
        """Test that the API URL is constructed correctly."""
        with patch("main.make_jewel_request", return_value=[]) as mock_request:
            await search_game("Test Query", mock_context)

            # Two words should remain unchanged
            expected_url = f"{JEWEL_API_BASE}/games/?search=Test Query"
            mock_request.assert_called_once_with(expected_url, ctx=mock_context)

    @pytest.mark.asyncio
    async def test_keyword_filtering_logic(self, mock_context):
        """Test that keywords shorter than 4 characters are filtered out from long queries."""
        with patch("main.make_jewel_request", return_value=[]) as mock_request:
            await search_game("The Legend of Zelda", mock_context)

            # "The" (3 chars), "of" (2 chars) should be filtered out
            # Only "Legend" and "Zelda" (>3 chars) should remain
            # Order may vary due to set() usage in normalize_query
            call_args = mock_request.call_args[0]
            url = call_args[0]
            assert f"{JEWEL_API_BASE}/games/?search=" in url
            search_params = url.split("search=")[1]
            keywords = search_params.split(",")
            assert set(keywords) == {"Legend", "Zelda"}


class TestEnvironmentVariables:
    """Test environment variable handling."""

    def test_environment_variables_loaded(self):
        """Test that environment variables are properly loaded."""
        # These should be loaded from environment or None
        assert JEWEL_API_BASE == os.getenv("JEWEL_API_BASE_URL")
        assert JEWEL_API_TOKEN == os.getenv("JEWEL_API_TOKEN")

    def test_user_agent_constant(self):
        """Test that USER_AGENT constant is set correctly."""
        assert USER_AGENT == "jewel-mcp-app/1.0"


class TestIntegration:
    """Integration tests combining multiple components."""

    @pytest.mark.asyncio
    async def test_full_search_flow(self, mock_context):
        """Test the complete search flow from query to formatted result."""
        mock_games_data = [
            {
                "name": "Final Fantasy XIV",
                "platforms_meta_data": [
                    {"platform": {"name": "PC"}},
                    {"platform": {"name": "PlayStation 4"}},
                    {"platform": {"name": "PlayStation 5"}},
                ],
            }
        ]

        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_games_data
            mock_response.raise_for_status.return_value = None

            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            result = await search_game("Final Fantasy XIV", mock_context)

            # Verify the complete flow
            assert "Final Fantasy XIV" in str(result)
            assert "PC" in str(result)
            assert "PlayStation 4" in str(result)
            assert "PlayStation 5" in str(result)

            # Verify the API was called correctly - 3+ words get filtered
            call_args = mock_client.return_value.__aenter__.return_value.get.call_args
            # Check if there are positional arguments or only keyword arguments
            if call_args[0]:
                url = call_args[0][0]
            else:
                url = call_args[1]["url"]
            assert f"{JEWEL_API_BASE}/games/?search=" in url
            search_params = url.split("search=")[1]
            keywords = search_params.split(",")
            assert set(keywords) == {"Final", "Fantasy"}

            # Verify headers
            headers = call_args[1]["headers"]
            assert headers["Authorization"] == f"Bearer {JEWEL_API_TOKEN}"
