"""Tests for the GraphQL MCP server."""

import json
import pytest
import httpx
from main import execute_graphql, get_config


@pytest.fixture
def config():
    return {
        "api_url": "https://api.example.com/graphql",
        "api_key": "test-key-123",
        "auth_header": "Authorization",
        "timeout": 5.0,
    }


def make_response(data: dict, status_code: int = 200) -> httpx.Response:
    return httpx.Response(
        status_code=status_code,
        json=data,
        request=httpx.Request("POST", "https://api.example.com/graphql"),
    )


class FakeClient(httpx.AsyncClient):
    """Test double that captures requests and returns canned responses."""

    def __init__(self, response: httpx.Response):
        super().__init__()
        self.response = response
        self.captured_request = None

    async def post(self, url, *, json=None, headers=None, timeout=None):
        self.captured_request = {
            "url": url,
            "json": json,
            "headers": headers,
            "timeout": timeout,
        }
        return self.response

    async def aclose(self):
        pass


@pytest.mark.asyncio
async def test_query_sends_correct_payload(config):
    response = make_response({"data": {"viewer": {"id": "1", "name": "Test"}}})
    client = FakeClient(response)

    result = await execute_graphql("query { viewer { id name } }", None, config, client)

    assert client.captured_request["url"] == "https://api.example.com/graphql"
    assert client.captured_request["json"] == {"query": "query { viewer { id name } }"}
    assert client.captured_request["headers"]["Authorization"] == "test-key-123"
    assert json.loads(result)["data"]["viewer"]["name"] == "Test"


@pytest.mark.asyncio
async def test_variables_included_when_provided(config):
    response = make_response({"data": {"issue": {"id": "abc"}}})
    client = FakeClient(response)
    variables = {"id": "abc"}

    await execute_graphql("query($id: String!) { issue(id: $id) { id } }", variables, config, client)

    assert client.captured_request["json"]["variables"] == {"id": "abc"}


@pytest.mark.asyncio
async def test_variables_omitted_when_none(config):
    response = make_response({"data": {}})
    client = FakeClient(response)

    await execute_graphql("query { viewer { id } }", None, config, client)

    assert "variables" not in client.captured_request["json"]


@pytest.mark.asyncio
async def test_graphql_errors_passed_through(config):
    error_body = {"data": None, "errors": [{"message": "Not found"}]}
    response = make_response(error_body)
    client = FakeClient(response)

    result = await execute_graphql("query { bad }", None, config, client)

    parsed = json.loads(result)
    assert parsed["errors"][0]["message"] == "Not found"


@pytest.mark.asyncio
async def test_http_error_raises(config):
    response = make_response({"message": "Unauthorized"}, status_code=401)
    client = FakeClient(response)

    with pytest.raises(httpx.HTTPStatusError):
        await execute_graphql("query { viewer { id } }", None, config, client)


@pytest.mark.asyncio
async def test_missing_api_key_raises():
    config = {
        "api_url": "https://api.example.com/graphql",
        "api_key": "",
        "auth_header": "Authorization",
        "timeout": 5.0,
    }

    with pytest.raises(RuntimeError, match="GRAPHQL_API_KEY environment variable is required"):
        await execute_graphql("query { viewer { id } }", None, config)


@pytest.mark.asyncio
async def test_missing_api_url_raises():
    config = {
        "api_url": "",
        "api_key": "some-key",
        "auth_header": "Authorization",
        "timeout": 5.0,
    }

    with pytest.raises(RuntimeError, match="GRAPHQL_API_URL environment variable is required"):
        await execute_graphql("query { viewer { id } }", None, config)


@pytest.mark.asyncio
async def test_custom_auth_header(config):
    config["auth_header"] = "X-API-Key"
    response = make_response({"data": {}})
    client = FakeClient(response)

    await execute_graphql("query { viewer { id } }", None, config, client)

    assert "X-API-Key" in client.captured_request["headers"]
    assert "Authorization" not in client.captured_request["headers"]


def test_get_config_defaults(monkeypatch):
    monkeypatch.delenv("GRAPHQL_API_URL", raising=False)
    monkeypatch.delenv("GRAPHQL_API_KEY", raising=False)
    monkeypatch.delenv("GRAPHQL_AUTH_HEADER", raising=False)
    monkeypatch.delenv("GRAPHQL_TIMEOUT", raising=False)

    config = get_config()

    assert config["api_url"] == ""
    assert config["api_key"] == ""
    assert config["auth_header"] == "Authorization"
    assert config["timeout"] == 30.0


def test_get_config_from_env(monkeypatch):
    monkeypatch.setenv("GRAPHQL_API_URL", "https://custom.api/gql")
    monkeypatch.setenv("GRAPHQL_API_KEY", "my-secret")
    monkeypatch.setenv("GRAPHQL_AUTH_HEADER", "X-Token")
    monkeypatch.setenv("GRAPHQL_TIMEOUT", "60")

    config = get_config()

    assert config["api_url"] == "https://custom.api/gql"
    assert config["api_key"] == "my-secret"
    assert config["auth_header"] == "X-Token"
    assert config["timeout"] == 60.0
