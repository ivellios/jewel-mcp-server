from typing import Any
import httpx
from mcp.server.fastmcp import FastMCP
import os
import logging


# Initialize FastMCP server
mcp = FastMCP("Jewel")

# Constants
JEWEL_API_BASE = os.getenv("JEWEL_API_BASE_URL")
JEWEL_API_TOKEN = os.getenv("JEWEL_API_TOKEN")
USER_AGENT = "jewel-mcp-app/1.0"

async def make_jewel_request(url: str) -> dict[str, Any] | None:
    """Make a request to the Jewel API with proper error handling."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",``
        "Authorization": f"Bearer {JEWEL_API_TOKEN}"
    }
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None


@mcp.tool()
async def search_game(query: str) -> str:
    """Search for a game on the Jewel database. 
    Will return a list of matching games with platforms on which the game is already owned.
    
    Args:
        query: The search query with at least a part of the searched game name. 
        Multiple names can be passed, separated by comma
    
    """
    query = ",".join([i.strip() for i in query.split(",")])
    url = f"{JEWEL_API_BASE}/games/?search={query}"
    games_results = await make_jewel_request(url)
    if games_results is None:
        return "Unable to fetch games or no games found."
    else:
        logging.info(games_results)
    
    games_list = f"""
    Looking for a game {query}.

    Games found:"""

    for game in games_results:
        logging.info(game)
        logging.info(game.get("name", "No name?"))
        platforms = ', '.join([platform.get("platform", {}).get('name') for platform in game['platforms_meta_data']])
        games_list += f"\n- {game['name']} ({platforms})"

    return games_list


if __name__ == "__main__":
    # Initialize and run the server
    mcp.run(transport='stdio')
