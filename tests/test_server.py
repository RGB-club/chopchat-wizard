"""ChopChat Wizard tests - server shape and gateway proxy behaviour."""

from __future__ import annotations

import asyncio
import json

import pytest

from chopchat_wizard.server import (
    DEFAULT_GATEWAY_URL,
    DEFAULT_SERVER_NAME,
    WizardConfigError,
    build_server,
    resolve_settings,
)

fastmcp = pytest.importorskip("fastmcp")


def test_resolve_settings_defaults():
    s = resolve_settings(api_key="nak_td_test", gateway_url=None,
                         collection=None, name=None)
    assert s["gateway_url"] == DEFAULT_GATEWAY_URL
    assert s["gateway_url"] == "https://knowledge.chopchat.io"
    assert s["name"] == DEFAULT_SERVER_NAME
    assert s["api_key"] == "nak_td_test"


def test_resolve_settings_requires_key_for_hosted(monkeypatch):
    monkeypatch.delenv("CHOPCHAT_API_KEY", raising=False)
    with pytest.raises(WizardConfigError):
        resolve_settings(api_key=None, gateway_url=None,
                         collection=None, name=None)


def test_resolve_settings_allows_keyless_local(monkeypatch):
    """A self-host gateway is open while it has no keys - no key needed."""
    monkeypatch.delenv("CHOPCHAT_API_KEY", raising=False)
    s = resolve_settings(api_key=None, gateway_url="http://127.0.0.1:8001",
                         collection=None, name=None, require_key=False)
    assert s["api_key"] == ""
    assert s["gateway_url"] == "http://127.0.0.1:8001"


def test_server_exposes_tool():
    server = build_server(api_key="nak_td_test")
    assert server.name == DEFAULT_SERVER_NAME


def test_tool_proxies_gateway(monkeypatch):
    """The tool forwards the query to POST /v1/query with the API key."""
    server = build_server(api_key="nak_td_test", gateway_url="http://gateway.test")

    captured = {}

    class FakeResponse:
        status_code = 200
        headers = {"content-type": "application/json"}

        def json(self):
            return {"results": [{"text": "answer", "sources": []}]}

    class FakeClient:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, json=None, headers=None):
            captured["url"] = url
            captured["json"] = json
            captured["headers"] = headers
            return FakeResponse()

    monkeypatch.setattr("httpx.AsyncClient", FakeClient)

    from fastmcp import Client

    async def run():
        async with Client(server) as mcp_client:
            return await mcp_client.call_tool(
                "search_community_knowledge", {"query": "how do I rotate a box?"}
            )

    result = asyncio.run(run())

    assert captured["url"] == "http://gateway.test/v1/query"
    assert captured["headers"]["X-API-Key"] == "nak_td_test"
    assert captured["headers"]["User-Agent"].startswith("chopchat-wizard/")
    assert captured["json"]["query"] == "how do I rotate a box?"
    payload = json.loads(result.content[0].text)
    assert payload == {"results": [{"text": "answer", "sources": []}]}


def test_tool_forwards_session_hints(monkeypatch):
    """Bridge hints and prior-turn fields reach the gateway unchanged."""
    server = build_server(api_key="nak_td_test", gateway_url="http://gateway.test")
    captured = {}

    class FakeResponse:
        status_code = 200
        headers = {"content-type": "application/json"}

        def json(self):
            return {"chunks": []}

    class FakeClient:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, json=None, headers=None):
            captured["json"] = json
            return FakeResponse()

    monkeypatch.setattr("httpx.AsyncClient", FakeClient)

    from fastmcp import Client

    async def run():
        async with Client(server) as mcp_client:
            return await mcp_client.call_tool(
                "search_community_knowledge",
                {
                    "query": "why does my DAT error?",
                    "version": "2025.19830",
                    "app_version": "2025.19830",
                    "error_texts": ["IndexError: list index out of range"],
                    "op_names": ["dattoCHOP"],
                    "prior_user_message": "how do I read a table?",
                    "prior_answer_digest": "Use a DAT execute callback.",
                },
            )

    asyncio.run(run())
    body = captured["json"]
    assert body["context"] == {
        "app_version": "2025.19830",
        "error_texts": ["IndexError: list index out of range"],
        "op_names": ["dattoCHOP"],
    }
    assert body["prior_user_message"] == "how do I read a table?"
    assert body["prior_answer_digest"] == "Use a DAT execute callback."


def test_tool_sends_no_key_header_when_keyless(monkeypatch):
    """A local (keyless) run must not send an empty X-API-Key header."""
    server = build_server(api_key="", gateway_url="http://127.0.0.1:8001")

    captured = {}

    class FakeResponse:
        status_code = 200
        headers = {"content-type": "application/json"}

        def json(self):
            return {"results": []}

    class FakeClient:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, json=None, headers=None):
            captured["url"] = url
            captured["headers"] = headers
            return FakeResponse()

    monkeypatch.setattr("httpx.AsyncClient", FakeClient)

    from fastmcp import Client

    async def run():
        async with Client(server) as mcp_client:
            return await mcp_client.call_tool(
                "search_community_knowledge", {"query": "anything"}
            )

    asyncio.run(run())

    assert captured["url"] == "http://127.0.0.1:8001/v1/query"
    assert "X-API-Key" not in captured["headers"]
    assert captured["headers"]["User-Agent"].startswith("chopchat-wizard/")


def test_tool_surfaces_the_gateway_detail(monkeypatch):
    """429 passes the gateway detail through instead of a quota-only guess."""
    server = build_server(api_key="nak_td_test", gateway_url="http://gateway.test")

    class FakeResponse:
        status_code = 429
        headers = {
            "content-type": "application/json",
            "retry-after": "12",
        }

        def json(self):
            return {"detail": "too many concurrent clients on this key"}

    class FakeClient:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, json=None, headers=None):
            return FakeResponse()

    monkeypatch.setattr("httpx.AsyncClient", FakeClient)

    from fastmcp import Client
    from fastmcp.exceptions import ToolError

    async def run():
        async with Client(server) as mcp_client:
            return await mcp_client.call_tool(
                "search_community_knowledge", {"query": "anything"}
            )

    with pytest.raises(ToolError) as exc:
        asyncio.run(run())
    assert "too many concurrent clients" in str(exc.value)
    assert "retry in ~12s" in str(exc.value)


def test_server_advertises_version_and_read_only_annotation():
    server = build_server(api_key="nak_td_test")
    tools = asyncio.run(server.list_tools())
    tool = next(t for t in tools if t.name == "search_community_knowledge")
    assert tool.annotations is not None
    assert tool.annotations.read_only_hint is True
    assert server.instructions and "untrusted" in server.instructions.lower()


def test_legacy_alias_is_not_exposed():
    """The old search_knowledge name collides with the full editor MCP."""
    server = build_server(api_key="nak_td_test")
    names = {t.name for t in asyncio.run(server.list_tools())}
    assert names == {"search_community_knowledge"}


