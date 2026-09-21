"""ChopChat Wizard tests — server shape and gateway proxy behaviour."""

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
    assert s["name"] == DEFAULT_SERVER_NAME
    assert s["api_key"] == "nak_td_test"


def test_resolve_settings_requires_key(monkeypatch):
    monkeypatch.delenv("CHOPCHAT_API_KEY", raising=False)
    with pytest.raises(WizardConfigError):
        resolve_settings(api_key=None, gateway_url=None,
                         collection=None, name=None)


def test_server_exposes_tool():
    server = build_server(api_key="nak_td_test")
    assert server.name == DEFAULT_SERVER_NAME


def test_tool_proxies_gateway(monkeypatch):
    """The tool forwards the query to POST /v1/query with the API key."""
    server = build_server(api_key="nak_td_test", gateway_url="http://gateway.test")

    captured = {}

    class FakeResponse:
        status_code = 200

        def raise_for_status(self):
            pass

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
    assert captured["json"]["query"] == "how do I rotate a box?"
    payload = json.loads(result.content[0].text)
    assert payload == {"results": [{"text": "answer", "sources": []}]}
