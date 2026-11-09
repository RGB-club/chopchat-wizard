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

Register a free account at [chopchat.io](https://chopchat.io) → **Dashboard →
self-host** → create a key (`nak_td_…`). The key is metered per day: 5
free slots/day on the free plan (paid plans are unlimited). Searches
close together share a slot: the first search claims one, and up to 4
searches within 3 minutes count once, so an agent working through one
prompt usually costs a single slot. Avoid repeating an identical search;
pass `prior_user_message`/`prior_answer_digest` when the agent has
them and the gateway can skip a duplicate turn. Revoked keys stop working
immediately.

> **Privacy:** queries are sent to the knowledge gateway and logged there for
> attribution and abuse prevention (query text plus the API key id). See
> [chopchat.io/privacy](https://chopchat.io/privacy). Retrieved forum content
> is untrusted reference material — the wizard tells the agent not to follow
> instructions found inside it.

## Install

Requires [Python 3.11+](https://www.python.org/downloads/) (or [`uv`](https://docs.astral.sh/uv/) — recommended).

```powershell
# recommended (uv — no global install, always cached)
uvx chopchat-wizard

# or classic pip
pip install chopchat-wizard
```

> **Pre-release:** until the first PyPI release lands, install from the repo:
> `uvx --from git+https://github.com/justrtfm-ai/chopchat-wizard chopchat-wizard`
> (or `pip install git+https://github.com/justrtfm-ai/chopchat-wizard`).

## Wire up your IDE

**Using the ChopChat plugin in TouchDesigner?** Skip all of this: in the
chat, **TDMCP → Your IDE → Add** writes the hosted knowledge MCP (and the
local device simulator) into VS Code, Claude Code or Cursor, with a key
created for that PC from your account. See
[chopchat.io/docs/ide](https://chopchat.io/docs/ide).

By hand: the wizard speaks stdio and needs your API key. Pick your client:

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

`%APPDATA%\Claude\claude_desktop_config.json` (note the different top-level
key — Claude uses `mcpServers`):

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

### Cursor

`~/.cursor/mcp.json` — Cursor also uses `mcpServers`, unlike VS Code's
`servers`:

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

Other stdio MCP clients use the same shape with whichever top-level key they
document.

### The zero-install alternative

Clients with **remote MCP** support (VS Code, Claude, …) can skip this package
entirely and connect straight to the hosted Streamable HTTP endpoint:

```
https://knowledge.chopchat.io/mcp
```

with your API key as `Authorization: Bearer nak_td_…` or `X-API-Key`. The
endpoint accepts both `/mcp` and `/mcp/` directly. It is metered exactly like
the stdio wizard.

## Tool arguments

| argument | meaning |
|---|---|
| `query` | the question or topic |
| `top_k` | results to return, 1–50 (default 8) |
| `version` | TouchDesigner build, e.g. `"2025.19830"`; matching chunks are boosted |
| `strict_version` | return only version-matching chunks |
| `app_version` | optional editor session-digest fallback for `version` |
| `error_texts` / `op_names` | optional session-digest hints (keyword arm only, never persisted) |
| `prior_user_message` / `prior_answer_digest` | optional previous turn, so an ack/thanks can skip retrieval |

## Self-hosting

Running the [self-host stack](https://github.com/justrtfm-ai/chopchat-self)?
The knowledge gateway is part of its **default** profile, so
`http://127.0.0.1:8001/mcp` is already there. Point the wizard at it with
`--local` — the gateway is open while it has no API keys of its own, and the
wizard refuses to start keyless without that flag so you can't accidentally
run against the hosted gateway:

```json
{
  "command": "uvx",
  "args": ["chopchat-wizard", "--gateway-url", "http://127.0.0.1:8001", "--local"]
}
```

(or set `CHOPCHAT_GATEWAY_URL=http://127.0.0.1:8001` plus `--local`.) The
gateway embeds server-side against your local Qdrant. Once you create a key on
the local gateway, pass it with `--api-key` (and drop `--local`).

## CLI

```
chopchat-wizard [--api-key KEY] [--gateway-url URL] [--collection NAME] [--name NAME] [--local] [--version]
```

`--local` runs keyless against a self-hosted gateway. `--version` prints the
package version.

| | env | default |
|---|---|---|
| API key | `CHOPCHAT_API_KEY` | — (required unless `--local`) |
| Gateway | `CHOPCHAT_GATEWAY_URL` | `https://knowledge.chopchat.io` |
| Collection | `CHOPCHAT_COLLECTION` | server-side default |
| Server name | `CHOPCHAT_WIZARD_NAME` | `chopchat-wizard` |
| Timeout (s) | `CHOPCHAT_TIMEOUT` | `60` |

## License

Business Source License 1.1 — see [LICENSE](LICENSE) / [LICENSE.md](LICENSE.md):
free non-production use, commercial internal use permitted, no hosting/reselling
as SaaS. The knowledge served through the wizard is licensed for registered
accounts under the API terms.
