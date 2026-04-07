# linear-graphql-mcp

MCP server that exposes Linear's GraphQL API as a single `linear_graphql` tool. Works with Claude Code, Cursor, and any MCP client.

## Setup

```bash
uv sync
```

Set your Linear API key:

```bash
export LINEAR_API_KEY=lin_api_...
```

Get one at [Linear Settings > API](https://linear.app/settings/api).

## Usage with Claude Code

```bash
claude --mcp-config mcp.json
```

Where `mcp.json` contains:

```json
{
  "mcpServers": {
    "linear-graphql": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/linear-graphql-mcp", "python", "main.py"],
      "env": {
        "LINEAR_API_KEY": "lin_api_..."
      }
    }
  }
}
```

## Tool

### `linear_graphql`

Execute any GraphQL query or mutation against Linear.

**Parameters:**
- `query` (string, required) — A GraphQL query or mutation document
- `variables` (object, optional) — GraphQL variables

**Examples:**

```graphql
# List issues
query {
  issues(first: 10) {
    nodes { id identifier title state { name } }
  }
}

# Create a comment
mutation($issueId: String!, $body: String!) {
  commentCreate(input: { issueId: $issueId, body: $body }) {
    success
    comment { id url }
  }
}

# Introspect mutations
query { __type(name: "Mutation") { fields { name } } }
```
