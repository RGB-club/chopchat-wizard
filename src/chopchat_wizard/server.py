"""ChopChat Wizard MCP server.

A slim, knowledge-only MCP: IDE agents (VS Code, Claude Code, Cursor, ...) get
the ChopChat community knowledge base (RAG over forum, docs and chat) — one
tool, no patch-editing capability, composes with any other MCP.

Talks to the ChopChat knowledge gateway:
- hosted (default):   https://chopchat.ai   — auth via your ``nak_td_…`` API key
- self-hosted stack:  your local gateway (``CHOPCHAT_GATEWAY_URL``, e.g.
  ``http://localhost:8001`` when the ``wizard`` compose profile is enabled)

The gateway embeds server-side; nothing to install beyond this package.
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

DEFAULT_GATEWAY_URL = "https://chopchat.ai"
DEFAULT_SERVER_NAME = "chopchat-wizard"


class WizardConfigError(RuntimeError):
    """Raised when the wizard is started without usable credentials."""


def resolve_settings(
    api_key: Optional[str] = None,
    gateway_url: Optional[str] = None,
    collection: Optional[str] = None,
    name: Optional[str] = None,
) -> Dict[str, str]:
    """CLI args > environment > defaults."""
    key = (api_key or os.environ.get("CHOPCHAT_API_KEY", "")).strip()
    url = (gateway_url or os.environ.get("CHOPCHAT_GATEWAY_URL", "")).strip()
    if not url:
        url = DEFAULT_GATEWAY_URL
    coll = (collection if collection is not None
            else os.environ.get("CHOPCHAT_COLLECTION", "")).strip()
    server_name = (name or os.environ.get("CHOPCHAT_WIZARD_NAME", "")).strip()
    settings = {
        "api_key": key,
        "gateway_url": url.rstrip("/"),
        "collection": coll,
        "name": server_name or DEFAULT_SERVER_NAME,
    }
    if not settings["api_key"]:
        raise WizardConfigError(
            "missing API key — set CHOPCHAT_API_KEY (or pass --api-key). "
            "Create one at https://chopchat.ai (Dashboard → self-host)."
        )
    return settings


def build_server(
    api_key: str,
    gateway_url: str = DEFAULT_GATEWAY_URL,
    collection: Optional[str] = None,
    name: str = DEFAULT_SERVER_NAME,
):
    """stdio MCP server proxying the ChopChat knowledge gateway.

    The gateway embeds server-side; the wizard only forwards queries.
    """
    from fastmcp import FastMCP

    mcp = FastMCP(name)
    base_url = gateway_url.rstrip("/")

    @mcp.tool
    async def search_community_knowledge(
        query: str,
        top_k: int = 8,
        version: Optional[str] = None,
        strict_version: bool = False,
    ) -> Dict[str, Any]:
        """Search the ChopChat community knowledge base (forum threads, official docs, chat).

        Semantic search over the community archive — best for conceptual
        questions and paraphrased how-tos. Returns the most relevant chunks
        with source metadata and the community contributors behind them.

        ``version``: prefer content for a specific platform version/build
        (e.g. "2025.19830"). Matching chunks are boosted; set ``strict_version``
        to return only version-matching chunks.
        """
        import httpx

        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                f"{base_url}/v1/query",
                json={
                    "query": query,
                    "top_k": top_k,
                    "collection": collection or None,
                    "version": version,
                    "strict_version": strict_version,
                },
                headers={"X-API-Key": api_key},
            )
        if r.status_code == 429:
            raise ValueError("daily quota exceeded — upgrade your plan or retry tomorrow")
        if r.status_code == 401:
            raise ValueError("invalid or missing API key")
        r.raise_for_status()
        return r.json()

    return mcp
