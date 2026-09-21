# ChopChat Wizard

**The knowledge-only MCP for TouchDesigner.** Give IDE agents (VS Code, Claude
Code, Cursor, Kilo, …) the ChopChat community knowledge base — RAG over forum
threads, official docs and chat — as one tool: `search_community_knowledge`.

Deliberately **slim**: no patch-editing, no editor control. It composes with
any other MCP (an editor MCP, TWOZERO, …) or works entirely on its own.

```
you (IDE) ──stdio──► chopchat-wizard ──► ChopChat knowledge gateway
                                           (embeds server-side, returns
                                            chunks + community attribution)
```

## Get a key

Register a free account at [chopchat.ai](https://chopchat.ai) → **Dashboard →
self-host** → create a key (`nak_td_…`). The key is metered per day; revoked
keys stop working immediately.

## Install

Requires [Python 3.10+](https://www.python.org/downloads/) (or [`uv`](https://docs.astral.sh/uv/) — recommended).

```powershell
# recommended (uv — no global install, always cached)
uvx chopchat-wizard

# or classic pip
pip install chopchat-wizard
```

## Wire up your IDE

The wizard speaks stdio and needs your API key. Pick your client:

### VS Code

`.vscode/mcp.json` (or *MCP: Add Server* → stdio):

```json
{
  "servers": {
    "chopchat-wizard": {
      "command": "uvx",
      "args": ["chopchat-wizard"],
      "env": { "CHOPCHAT_API_KEY": "nak_td_…" }
    }
  }
}
```

### Claude Desktop

`%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "chopchat-wizard": {
      "command": "uvx",
      "args": ["chopchat-wizard"],
      "env": { "CHOPCHAT_API_KEY": "nak_td_…" }
    }
  }
}
```

### Claude Code

```powershell
claude mcp add chopchat-wizard -e CHOPCHAT_API_KEY=nak_td_… -- uvx chopchat-wizard
```

### Cursor / others

Any client that speaks stdio MCP — same JSON shape as VS Code.

### The zero-install alternative

Clients with **remote MCP** support (VS Code, Claude, …) can skip this package
entirely and connect straight to the hosted Streamable HTTP endpoint:
`https://chopchat.ai/mcp` with your API key (`Authorization: Bearer nak_td_…`
or `X-API-Key`).

## Self-hosting

Running the [self-host stack](https://github.com/justrtfm-ai/chopchat-self)?
Enable the wizard profile and point the wizard at your local gateway:

```powershell
docker compose --profile wizard up -d
```

Then in your MCP client config:

```json
{
  "command": "uvx",
  "args": ["chopchat-wizard", "--gateway-url", "http://localhost:8001"],
  "env": { "CHOPCHAT_API_KEY": "nak_td_…" }
}
```

(or `CHOPCHAT_GATEWAY_URL=http://localhost:8001` — the gateway embeds
server-side against your local Qdrant, and stays open while no API keys exist).

## CLI

```
chopchat-wizard [--api-key KEY] [--gateway-url URL] [--collection NAME] [--name NAME]
```

| | env | default |
|---|---|---|
| API key | `CHOPCHAT_API_KEY` | — (required) |
| Gateway | `CHOPCHAT_GATEWAY_URL` | `https://chopchat.ai` |
| Collection | `CHOPCHAT_COLLECTION` | server-side default |
| Server name | `CHOPCHAT_WIZARD_NAME` | `chopchat-wizard` |

## License

Business Source License 1.1 — see [LICENSE](LICENSE) / [LICENSE.md](LICENSE.md):
free non-production use, commercial internal use permitted, no hosting/reselling
as SaaS. The knowledge served through the wizard is licensed for registered
accounts under the API terms.
