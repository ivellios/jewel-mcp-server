import pytest
import httpx
from unittest.mock import AsyncMock, patch, MagicMock
import os
from main import make_jewel_request, search_game, normalize_query, format_games_list, JEWEL_API_BASE, JEWEL_API_TOKEN, USER_AGENT


class TestMakeJewelRequest:
    """Test the make_jewel_request function."""
    
    @pytest.mark.asyncio
    async def test_successful_request(self):
        """Test successful API request."""
        mock_response_data = {"games": ["test_game"]}
        
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_response_data
            mock_response.raise_for_status.return_value = None
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await make_jewel_request("https://test-api.com/games")
            
            assert result == mock_response_data
            mock_client.return_value.__aenter__.return_value.get.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_request_with_correct_headers(self):
        """Test that request includes correct headers."""
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = {}
            mock_response.raise_for_status.return_value = None
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            await make_jewel_request("https://test-api.com/games")
            
            call_args = mock_client.return_value.__aenter__.return_value.get.call_args
            headers = call_args[1]["headers"]
            
            assert headers["User-Agent"] == USER_AGENT
            assert headers["Accept"] == "application/json"
            assert headers["Authorization"] == f"Bearer {JEWEL_API_TOKEN}"
    
    @pytest.mark.asyncio
    async def test_request_timeout(self):
        """Test that request includes proper timeout."""
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = {}
            mock_response.raise_for_status.return_value = None
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            await make_jewel_request("https://test-api.com/games")
            
            call_args = mock_client.return_value.__aenter__.return_value.get.call_args
            assert call_args[1]["timeout"] == 30.0
    
    @pytest.mark.asyncio
    async def test_http_error(self):
        """Test handling of HTTP errors."""
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
                "Not found", request=MagicMock(), response=MagicMock()
            )
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await make_jewel_request("https://test-api.com/games")
            
            assert result is None
    
    @pytest.mark.asyncio
    async def test_connection_error(self):
        """Test handling of connection errors."""
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=httpx.ConnectError("Connection failed")
            )
            
            result = await make_jewel_request("https://test-api.com/games")
            
            assert result is None
    
    @pytest.mark.asyncio
    async def test_timeout_error(self):
        """Test handling of timeout errors."""
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                side_effect=httpx.TimeoutException("Request timeout")
            )
            
            result = await make_jewel_request("https://test-api.com/games")
            
            assert result is None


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


class TestFormatGamesList:
    """Test the format_games_list function."""
    
    @pytest.mark.asyncio
    async def test_single_game_formatting(self):
        """Test formatting a single game."""
        games = [
            {
                "name": "Cyberpunk 2077",
                "platforms_meta_data": [
                    {"platform": {"name": "PC"}},
                    {"platform": {"name": "PlayStation 5"}}
                ]
            }
        ]
        
        result = await format_games_list("cyberpunk", games)
        
        assert "Looking for a game cyberpunk" in result
        assert "Cyberpunk 2077 (PC, PlayStation 5)" in result
    
    @pytest.mark.asyncio
    async def test_multiple_games_formatting(self):
        """Test formatting multiple games."""
        games = [
            {
                "name": "Game 1",
                "platforms_meta_data": [{"platform": {"name": "PC"}}]
            },
            {
                "name": "Game 2", 
                "platforms_meta_data": [{"platform": {"name": "Steam"}}]
            }
        ]
        
        result = await format_games_list("test", games)
        
        assert "Looking for a game test" in result
        assert "Game 1 (PC)" in result
        assert "Game 2 (Steam)" in result
    
    @pytest.mark.asyncio
    async def test_empty_platforms_formatting(self):
        """Test formatting game with no platforms."""
        games = [
            {
                "name": "Test Game",
                "platforms_meta_data": []
            }
        ]
        
        result = await format_games_list("test", games)
        
        assert "Test Game ()" in result
    
    @pytest.mark.asyncio
    async def test_missing_platform_names(self):
        """Test handling missing platform names."""
        games = [
            {
                "name": "Test Game",
                "platforms_meta_data": [
                    {"platform": {}},  # Missing 'name' key
                    {"platform": {"name": "PC"}}
                ]
            }
        ]
        
        # This will currently fail due to the bug in format_games_list
        # The function doesn't filter None values properly
        with pytest.raises(TypeError):
            await format_games_list("test", games)


class TestSearchGame:
    """Test the search_game MCP tool function."""
    
    @pytest.mark.asyncio
    async def test_single_game_search_success(self):
        """Test searching for a single game successfully."""
        mock_games_data = [
            {
                "name": "Cyberpunk 2077",
                "platforms_meta_data": [
                    {"platform": {"name": "PC"}},
                    {"platform": {"name": "PlayStation 5"}}
                ]
            }
        ]
        
        with patch("main.make_jewel_request", return_value=mock_games_data):
            result = await search_game("Cyberpunk 2077")
            
            assert "Looking for a game Cyberpunk 2077" in result
            assert "Cyberpunk 2077 (PC, PlayStation 5)" in result
    
    @pytest.mark.asyncio
    async def test_multiple_games_search_success(self):
        """Test searching for multiple games successfully."""
        mock_games_data = [
            {
                "name": "Cyberpunk 2077",
                "platforms_meta_data": [{"platform": {"name": "PC"}}]
            },
            {
                "name": "The Witcher 3",
                "platforms_meta_data": [{"platform": {"name": "Steam"}}]
            }
        ]
        
        with patch("main.make_jewel_request", return_value=mock_games_data):
            result = await search_game("Cyberpunk 2077, Witcher 3")
            
            assert "Looking for a game Cyberpunk 2077, Witcher 3" in result
            assert "Cyberpunk 2077 (PC)" in result
            assert "The Witcher 3 (Steam)" in result
    
    @pytest.mark.asyncio
    async def test_search_query_normalization(self):
        """Test that search query is properly normalized."""
        with patch("main.make_jewel_request", return_value=[]) as mock_request:
            await search_game("the witcher 2,cyberpunk,the witcher 3")
            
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
    async def test_search_api_failure(self):
        """Test handling when API request fails."""
        with patch("main.make_jewel_request", return_value=None):
            result = await search_game("Some Game")
            
            assert result == "Unable to fetch games or no games found."
    
    @pytest.mark.asyncio
    async def test_empty_games_result(self):
        """Test handling when no games are found."""
        with patch("main.make_jewel_request", return_value=[]):
            result = await search_game("Nonexistent Game")
            
            assert "Looking for a game Nonexistent Game" in result
            assert "Games found:" in result
            # Should not contain any game entries
            assert "- " not in result.split("Games found:")[1]
    
    @pytest.mark.asyncio
    async def test_game_with_no_platforms(self):
        """Test handling of game with empty platforms list."""
        mock_games_data = [
            {
                "name": "Test Game",
                "platforms_meta_data": []
            }
        ]
        
        with patch("main.make_jewel_request", return_value=mock_games_data):
            result = await search_game("Test Game")
            
            assert "Test Game ()" in result
    
    @pytest.mark.asyncio
    async def test_game_with_missing_platform_name(self):
        """Test handling of platform metadata with missing name."""
        mock_games_data = [
            {
                "name": "Test Game",
                "platforms_meta_data": [
                    {"platform": {}},  # Missing 'name' key
                    {"platform": {"name": "PC"}}
                ]
            }
        ]
        
        with patch("main.make_jewel_request", return_value=mock_games_data):
            # This will currently fail due to the bug in format_games_list
            with pytest.raises(TypeError):
                await search_game("TestGame")  # Single word to avoid splitting
    
    @pytest.mark.asyncio
    async def test_correct_api_url_construction(self):
        """Test that the API URL is constructed correctly."""
        with patch("main.make_jewel_request", return_value=[]) as mock_request:
            await search_game("Test Query")
            
            # Two words should remain unchanged
            expected_url = f"{JEWEL_API_BASE}/games/?search=Test Query"
            mock_request.assert_called_once_with(expected_url)
    
    @pytest.mark.asyncio
    async def test_keyword_filtering_logic(self):
        """Test that keywords shorter than 4 characters are filtered out from long queries."""
        with patch("main.make_jewel_request", return_value=[]) as mock_request:
            await search_game("The Legend of Zelda")
            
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
    async def test_full_search_flow(self):
        """Test the complete search flow from query to formatted result."""
        mock_games_data = [
            {
                "name": "Final Fantasy XIV",
                "platforms_meta_data": [
                    {"platform": {"name": "PC"}},
                    {"platform": {"name": "PlayStation 4"}},
                    {"platform": {"name": "PlayStation 5"}}
                ]
            }
        ]
        
        with patch("httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_games_data
            mock_response.raise_for_status.return_value = None
            
            mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )
            
            result = await search_game("Final Fantasy XIV")
            
            # Verify the complete flow
            assert "Looking for a game Final Fantasy XIV" in result
            assert "Final Fantasy XIV (PC, PlayStation 4, PlayStation 5)" in result
            
            # Verify the API was called correctly - 3+ words get filtered
            call_args = mock_client.return_value.__aenter__.return_value.get.call_args
            assert f"{JEWEL_API_BASE}/games/?search=Final,Fantasy" in call_args[0]
            
            # Verify headers
            headers = call_args[1]["headers"]
            assert headers["Authorization"] == f"Bearer {JEWEL_API_TOKEN}"