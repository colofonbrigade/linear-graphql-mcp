"""MCP server exposing Linear's GraphQL API as a tool."""

import os
import httpx
from mcp.server.fastmcp import FastMCP

LINEAR_API_URL = "https://api.linear.app/graphql"

mcp = FastMCP("linear-graphql")


def _get_api_key() -> str:
    key = os.environ.get("LINEAR_API_KEY")
    if not key:
        raise RuntimeError(
            "LINEAR_API_KEY environment variable is required. "
            "Get one at https://linear.app/settings/api"
        )
    return key


@mcp.tool()
async def linear_graphql(query: str, variables: dict | None = None) -> str:
    """Execute a GraphQL query or mutation against the Linear API.

    Args:
        query: A GraphQL query or mutation document.
        variables: Optional GraphQL variables object.
    """
    api_key = _get_api_key()

    payload = {"query": query}
    if variables:
        payload["variables"] = variables

    async with httpx.AsyncClient() as client:
        response = await client.post(
            LINEAR_API_URL,
            json=payload,
            headers={
                "Authorization": api_key,
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )
        response.raise_for_status()
        return response.text


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
