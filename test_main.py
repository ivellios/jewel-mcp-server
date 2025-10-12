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

# Import the decorated functions and extract the underlying functions
from main import (
    add_game as add_game_tool,
)
from main import (
    get_platforms as get_platforms_tool,
)
from main import (
    get_vendors as get_vendors_tool,
)
from main import (
    search_game as search_game_tool,
)

search_game = search_game_tool.fn
get_vendors = get_vendors_tool.fn
get_platforms = get_platforms_tool.fn
add_game = add_game_tool.fn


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

    @pytest.mark.asyncio
    async def test_successful_post_request(self, mock_context):
        """Test successful POST API request."""
        mock_response_data = {"id": 1, "name": "test_game"}
        test_data = {"name": "test_game", "platform": "PC"}

        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_response_data
            mock_response.raise_for_status.return_value = None

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            result = await make_jewel_request(
                "https://test-api.com/games",
                mock_context,
                method="post",
                data=test_data,
            )

            assert result == mock_response_data
            mock_client.return_value.__aenter__.return_value.post.assert_called_once()

    @pytest.mark.asyncio
    async def test_post_request_with_correct_headers(self, mock_context):
        """Test that POST request includes correct headers."""
        test_data = {"name": "test_game"}

        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = {}
            mock_response.raise_for_status.return_value = None

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            await make_jewel_request(
                "https://test-api.com/games",
                mock_context,
                method="post",
                data=test_data,
            )

            call_args = mock_client.return_value.__aenter__.return_value.post.call_args
            headers = call_args[1]["headers"]

            assert headers["User-Agent"] == USER_AGENT
            assert headers["Accept"] == "application/json"
            assert headers["Authorization"] == f"Bearer {JEWEL_API_TOKEN}"

    @pytest.mark.asyncio
    async def test_post_request_includes_json_data(self, mock_context):
        """Test that POST request includes JSON data payload."""
        test_data = {"name": "test_game", "platform": "PC", "price": 59.99}

        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = {}
            mock_response.raise_for_status.return_value = None

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            await make_jewel_request(
                "https://test-api.com/games",
                mock_context,
                method="post",
                data=test_data,
            )

            call_args = mock_client.return_value.__aenter__.return_value.post.call_args
            assert call_args[1]["json"] == test_data

    @pytest.mark.asyncio
    async def test_post_request_timeout(self, mock_context):
        """Test that POST request includes proper timeout."""
        test_data = {"name": "test_game"}

        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = {}
            mock_response.raise_for_status.return_value = None

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            await make_jewel_request(
                "https://test-api.com/games",
                mock_context,
                method="post",
                data=test_data,
            )

            call_args = mock_client.return_value.__aenter__.return_value.post.call_args
            assert call_args[1]["timeout"] == 30.0

    @pytest.mark.asyncio
    async def test_post_http_error(self, mock_context):
        """Test handling of HTTP errors in POST request."""
        test_data = {"name": "test_game"}

        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
                "Bad request", request=MagicMock(), response=MagicMock()
            )

            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            with pytest.raises(RuntimeError):
                await make_jewel_request(
                    "https://test-api.com/games",
                    mock_context,
                    method="post",
                    data=test_data,
                )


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


class TestGetVendors:
    """Test the get_vendors MCP tool function."""

    @pytest.mark.asyncio
    async def test_get_vendors_success(self, mock_context):
        """Test successful vendor retrieval."""
        mock_vendors_data = [
            {"id": 1, "name": "Steam"},
            {"id": 2, "name": "GOG"},
            {"id": 3, "name": "Epic Games Store"},
        ]

        with patch("main.make_jewel_request", return_value=mock_vendors_data):
            result = await get_vendors(mock_context)

            assert result == ["Steam", "GOG", "Epic Games Store"]

    @pytest.mark.asyncio
    async def test_get_vendors_returns_name_list(self, mock_context):
        """Test that get_vendors extracts only names from vendor objects."""
        mock_vendors_data = [
            {"id": 1, "name": "Vendor A", "other_field": "value"},
            {"id": 2, "name": "Vendor B", "other_field": "value"},
        ]

        with patch("main.make_jewel_request", return_value=mock_vendors_data):
            result = await get_vendors(mock_context)

            assert isinstance(result, list)
            assert all(isinstance(name, str) for name in result)
            assert result == ["Vendor A", "Vendor B"]

    @pytest.mark.asyncio
    async def test_get_vendors_empty_list(self, mock_context):
        """Test handling empty vendor list."""
        with patch("main.make_jewel_request", return_value=[]):
            result = await get_vendors(mock_context)

            assert result == []

    @pytest.mark.asyncio
    async def test_get_vendors_api_failure(self, mock_context):
        """Test error handling when API request fails."""
        with patch(
            "main.make_jewel_request", side_effect=RuntimeError("API connection failed")
        ):
            result = await get_vendors(mock_context)

            assert isinstance(result, str)
            assert "API connection failed" in result

    @pytest.mark.asyncio
    async def test_get_vendors_correct_url(self, mock_context):
        """Test that the correct API URL is constructed."""
        with patch("main.make_jewel_request", return_value=[]) as mock_request:
            await get_vendors(mock_context)

            expected_url = f"{JEWEL_API_BASE}/vendors/"
            mock_request.assert_called_once_with(expected_url, ctx=mock_context)


class TestGetPlatforms:
    """Test the get_platforms MCP tool function."""

    @pytest.mark.asyncio
    async def test_get_platforms_success(self, mock_context):
        """Test successful platform retrieval."""
        mock_platforms_data = [
            {"id": 1, "name": "PC"},
            {"id": 2, "name": "PlayStation 5"},
            {"id": 3, "name": "Xbox Series X"},
        ]

        with patch("main.make_jewel_request", return_value=mock_platforms_data):
            result = await get_platforms(mock_context)

            assert result == ["PC", "PlayStation 5", "Xbox Series X"]

    @pytest.mark.asyncio
    async def test_get_platforms_returns_name_list(self, mock_context):
        """Test that get_platforms extracts only names from platform objects."""
        mock_platforms_data = [
            {"id": 1, "name": "Platform A", "other_field": "value"},
            {"id": 2, "name": "Platform B", "other_field": "value"},
        ]

        with patch("main.make_jewel_request", return_value=mock_platforms_data):
            result = await get_platforms(mock_context)

            assert isinstance(result, list)
            assert all(isinstance(name, str) for name in result)
            assert result == ["Platform A", "Platform B"]

    @pytest.mark.asyncio
    async def test_get_platforms_empty_list(self, mock_context):
        """Test handling empty platform list."""
        with patch("main.make_jewel_request", return_value=[]):
            result = await get_platforms(mock_context)

            assert result == []

    @pytest.mark.asyncio
    async def test_get_platforms_api_failure(self, mock_context):
        """Test error handling when API request fails."""
        with patch(
            "main.make_jewel_request", side_effect=RuntimeError("API connection failed")
        ):
            result = await get_platforms(mock_context)

            assert isinstance(result, str)
            assert "API connection failed" in result

    @pytest.mark.asyncio
    async def test_get_platforms_correct_url(self, mock_context):
        """Test that the correct API URL is constructed."""
        with patch("main.make_jewel_request", return_value=[]) as mock_request:
            await get_platforms(mock_context)

            expected_url = f"{JEWEL_API_BASE}/platforms/"
            mock_request.assert_called_once_with(expected_url, ctx=mock_context)


class TestAddGame:
    """Test the add_game MCP tool function."""

    @pytest.mark.asyncio
    async def test_add_game_success(self, mock_context):
        """Test successful game addition and search result return."""
        mock_add_response = {"id": 1, "name": "New Game"}
        mock_search_response = [
            {
                "name": "New Game",
                "platforms_meta_data": [{"platform": {"name": "PC"}}],
            }
        ]

        with patch("main.make_jewel_request", return_value=mock_add_response):
            with patch("main.search_game_in_db", return_value=mock_search_response):
                result = await add_game("New Game", "PC", "Steam", 59.99, mock_context)

                assert result == mock_search_response
                assert "New Game" in str(result)

    @pytest.mark.asyncio
    async def test_add_game_with_all_parameters(self, mock_context):
        """Test that all parameters are passed correctly to the API."""
        mock_response = {"id": 1}

        with patch(
            "main.make_jewel_request", return_value=mock_response
        ) as mock_request:
            with patch("main.search_game_in_db", return_value=[]):
                await add_game("Test Game", "PlayStation 5", "PSN", 69.99, mock_context)

                # Verify the POST request was made with correct parameters
                assert mock_request.call_count >= 1
                call_args = mock_request.call_args

                # Check the data payload
                assert call_args[1]["data"] == {
                    "name": "Test Game",
                    "platform_name": "PlayStation 5",
                    "vendor_name": "PSN",
                    "price": 69.99,
                }
                assert call_args[1]["method"] == "post"

    @pytest.mark.asyncio
    async def test_add_game_returns_search_result(self, mock_context):
        """Test that add_game returns search results after adding."""
        mock_add_response = {"id": 1}
        mock_search_response = [
            {"name": "Cyberpunk 2077", "platforms_meta_data": []},
        ]

        with patch("main.make_jewel_request", return_value=mock_add_response):
            with patch(
                "main.search_game_in_db", return_value=mock_search_response
            ) as mock_search:
                result = await add_game(
                    "Cyberpunk 2077", "PC", "GOG", 29.99, mock_context
                )

                # Verify search was called with the game name
                mock_search.assert_called_once_with("Cyberpunk 2077", ctx=mock_context)
                assert result == mock_search_response

    @pytest.mark.asyncio
    async def test_add_game_api_failure(self, mock_context):
        """Test error handling when POST request fails."""
        with patch(
            "main.make_jewel_request",
            side_effect=RuntimeError("Failed to add game"),
        ):
            result = await add_game("Test Game", "PC", "Steam", 59.99, mock_context)

            assert isinstance(result, str)
            assert "Failed to add game" in result

    @pytest.mark.asyncio
    async def test_add_game_search_failure(self, mock_context):
        """Test error handling when subsequent search fails."""
        mock_add_response = {"id": 1}

        with patch("main.make_jewel_request", return_value=mock_add_response):
            with patch(
                "main.search_game_in_db",
                return_value="Failed to make request to the Jewel API",
            ):
                # When search fails, it returns an error string
                result = await add_game("Test Game", "PC", "Steam", 59.99, mock_context)

                assert isinstance(result, str)
                assert "Failed to make request" in result

    @pytest.mark.asyncio
    async def test_add_game_correct_url_and_method(self, mock_context):
        """Test that POST method is used with correct URL."""
        mock_response = {"id": 1}

        with patch(
            "main.make_jewel_request", return_value=mock_response
        ) as mock_request:
            with patch("main.search_game_in_db", return_value=[]):
                await add_game("Test Game", "PC", "Steam", 59.99, mock_context)

                # Verify the correct URL was used
                expected_url = f"{JEWEL_API_BASE}/games/"
                call_args = mock_request.call_args
                assert call_args[0][0] == expected_url
                assert call_args[1]["method"] == "post"

    @pytest.mark.asyncio
    async def test_add_game_with_special_characters(self, mock_context):
        """Test adding game with special characters in name."""
        mock_add_response = {"id": 1}
        mock_search_response = [{"name": "Game: Special Edition"}]

        with patch("main.make_jewel_request", return_value=mock_add_response):
            with patch("main.search_game_in_db", return_value=mock_search_response):
                result = await add_game(
                    "Game: Special Edition", "PC", "Steam", 39.99, mock_context
                )

                assert result == mock_search_response

    @pytest.mark.asyncio
    async def test_add_game_with_zero_price(self, mock_context):
        """Test adding a free game (price = 0)."""
        mock_add_response = {"id": 1}
        mock_search_response = [{"name": "Free Game"}]

        with patch(
            "main.make_jewel_request", return_value=mock_add_response
        ) as mock_request:
            with patch("main.search_game_in_db", return_value=mock_search_response):
                result = await add_game("Free Game", "PC", "Epic", 0.0, mock_context)

                # Verify price of 0.0 is passed correctly
                call_args = mock_request.call_args
                assert call_args[1]["data"]["price"] == 0.0
                assert result == mock_search_response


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
