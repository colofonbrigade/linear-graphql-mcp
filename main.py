"""MCP server exposing any GraphQL API as a tool."""

import os
import httpx
from mcp.server.fastmcp import FastMCP


def get_config() -> dict:
    """Read server config from environment variables."""
    return {
        "api_url": os.environ.get("GRAPHQL_API_URL", ""),
        "api_key": os.environ.get("GRAPHQL_API_KEY", ""),
        "auth_header": os.environ.get("GRAPHQL_AUTH_HEADER", "Authorization"),
        "timeout": float(os.environ.get("GRAPHQL_TIMEOUT", "30.0")),
    }


async def execute_graphql(
    query: str,
    variables: dict | None,
    config: dict,
    client: httpx.AsyncClient | None = None,
) -> str:
    """Execute a GraphQL request and return the response body."""
    if not config["api_url"]:
        raise RuntimeError("GRAPHQL_API_URL environment variable is required.")

    if not config["api_key"]:
        raise RuntimeError("GRAPHQL_API_KEY environment variable is required.")

    payload: dict = {"query": query}
    if variables:
        payload["variables"] = variables

    headers = {
        config["auth_header"]: config["api_key"],
        "Content-Type": "application/json",
    }

    should_close = client is None
    client = client or httpx.AsyncClient()
    try:
        response = await client.post(
            config["api_url"],
            json=payload,
            headers=headers,
            timeout=config["timeout"],
        )
        response.raise_for_status()
        return response.text
    finally:
        if should_close:
            await client.aclose()


mcp = FastMCP("graphql-mcp")


@mcp.tool()
async def graphql(query: str, variables: dict | None = None) -> str:
    """Execute a GraphQL query or mutation.

    Args:
        query: A GraphQL query or mutation document.
        variables: Optional GraphQL variables object.
    """
    config = get_config()
    return await execute_graphql(query, variables, config)


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
