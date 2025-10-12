import os
from typing import Any

import httpx
from fastmcp import Context, FastMCP

# Initialize FastMCP server
mcp = FastMCP("Jewel")

# Constants
JEWEL_API_BASE = os.getenv("JEWEL_API_BASE_URL")
JEWEL_API_TOKEN = os.getenv("JEWEL_API_TOKEN")
USER_AGENT = "jewel-mcp-app/1.0"


async def make_jewel_request(
    url: str, ctx: Context, method: str = "get", data: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    """Make a request to the Jewel API with proper error handling."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Authorization": f"Bearer {JEWEL_API_TOKEN}",
    }

    call_params: dict[str, Any] = {
        "url": url,
        "headers": headers,
        "timeout": 30.0,
    }

    if method == "post":
        call_params["json"] = data

    async with httpx.AsyncClient() as client:
        try:
            await ctx.info(
                f"Making request to the Jewel API: {url} with method {method}"
            )
            response = await getattr(client, method)(**call_params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            await ctx.error(f"Failed to make request to the Jewel API: {str(e)}")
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


async def search_game_in_db(query: str, ctx: Context) -> list[dict[str, Any]] | str:
    search_query = ",".join(await normalize_query(query))

    url: str = f"{JEWEL_API_BASE}/games/?search={search_query}"
    try:
        return await make_jewel_request(url, ctx=ctx)
    except RuntimeError as e:
        return str(e)


@mcp.tool
async def search_game(query: str, ctx: Context) -> list[dict[str, Any]] | str:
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
    return await search_game_in_db(query, ctx)


@mcp.tool
async def get_vendors(ctx: Context) -> list[str] | str:
    """Returns a list of vendors already available in the database."""
    url: str = f"{JEWEL_API_BASE}/vendors/"
    try:
        vendors = await make_jewel_request(url, ctx=ctx)
        return [vendor["name"] for vendor in vendors]
    except RuntimeError as e:
        return str(e)


@mcp.tool
async def get_platforms(ctx: Context) -> list[str] | str:
    """Returns a list of all platforms already available in the database."""
    url: str = f"{JEWEL_API_BASE}/platforms/"
    try:
        platforms = await make_jewel_request(url, ctx=ctx)
        return [platform["name"] for platform in platforms]
    except RuntimeError as e:
        return str(e)


@mcp.tool
async def add_game(
    name: str, platform: str, vendor: str, price: float, ctx: Context
) -> list[dict[str, Any]] | str:
    """Add a new game to the Jewel database. The game will be added as a new one
    with a current date as a date of purchase.

    Returns search result for the game name after it being added.

    Args:
        name (str): Name of the game
        platform (str): Name of the platform on which the game is available. If missing, a new one will be created.
        vendor (str): Name of the vendor from which the game was purchased. If missing, a new one will be created.
        price (float): Price of the game for which the purchase was made
    """

    url: str = f"{JEWEL_API_BASE}/games/"
    try:
        _ = await make_jewel_request(
            url,
            ctx=ctx,
            method="post",
            data={
                "name": name,
                "platform_name": platform,
                "vendor_name": vendor,
                "price": price,
            },
        )
        return await search_game_in_db(name, ctx=ctx)
    except RuntimeError as e:
        return str(e)


if __name__ == "__main__":
    # Initialize and run the server
    mcp.run()
