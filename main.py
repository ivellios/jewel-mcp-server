import os
from typing import Any

import httpx
from fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Jewel")

# Constants
JEWEL_API_BASE = os.getenv("JEWEL_API_BASE_URL")
JEWEL_API_TOKEN = os.getenv("JEWEL_API_TOKEN")
USER_AGENT = "jewel-mcp-app/1.0"


async def make_jewel_request(url: str) -> list[dict[str, Any]]:
    """Make a request to the Jewel API with proper error handling."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Authorization": f"Bearer {JEWEL_API_TOKEN}",
    }
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            raise RuntimeError("Failed to make request to the Jewel API") from e


async def normalize_query(query: str) -> list[str]:
    """
    Normalize the query by splitting it into keywords and removing short words.

    Args:
        query: The search query with at least a part of the searched game name.
        - The query works best when only the most significant word from the title is provided per game.
        - Multiple game names can be passed, separated by comma, but should still stick to the rule above.
        - For the lookup of the game with more than 2 words (space-separated) the title will be split by spaces
          and every word will be treated as a separate game title (leaving out words shorter than 4 characters like the, of, out, etc.)

        Examples:
        witcher,cyberpunk,the abyss -> resulting query: witcher,cyberpunk,the abyss
        the witcher 2,cyberpunk,the witcher 3 -> resulting query: witcher,cyberpunk
        LEGO The Skywalkers Saga,PEAK -> resulting query: LEGO,Skywalkers,Saga,PEAK
    """

    query_keywords = [i.strip() for i in query.split(",")]
    keywords = []
    for keyword in query_keywords:
        split_keywords = keyword.split(" ")
        if len(split_keywords) > 2:
            filtered_out_short_words = list(
                filter(lambda x: len(x) > 3, split_keywords)
            )
            keywords.extend(filtered_out_short_words)
        else:
            keywords.append(keyword)

    return list(set(keywords))


@mcp.tool
async def search_game(query: str) -> list[dict[str, Any]] | str:
    """Search for a game on the Jewel database.
    Will return a JSON list of matching games with platforms on which the game is already owned.

    Args:
        query: The search query with at least a part of the searched game name.
        - The query works best when only the most significant word from the title is provided per game.
        - Multiple game names can be passed, separated by comma, but should still stick to the rule above.
        - For the lookup of the game with more than 2 words (space-separated) the title will be split by spaces
          and every word will be treated as a separate game title (leaving out words shorter than 4 characters like the, of, out, etc.)

        Examples:
        witcher,cyberpunk,the abyss -> resulting query: witcher,cyberpunk,the abyss
        the witcher 2,cyberpunk,the witcher 3 -> resulting query: witcher,cyberpunk
        LEGO The Skywalkers Saga,PEAK -> resulting query: LEGO,Skywalkers,Saga,PEAK
    """
    search_query = ",".join(await normalize_query(query))

    url: str = f"{JEWEL_API_BASE}/games/?search={search_query}"
    try:
        return await make_jewel_request(url)
    except RuntimeError as e:
        return str(e)


if __name__ == "__main__":
    # Initialize and run the server
    mcp.run()
