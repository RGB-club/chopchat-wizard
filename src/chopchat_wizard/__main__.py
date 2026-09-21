"""ChopChat Wizard — stdio entry point for MCP clients."""

from __future__ import annotations

import argparse
import logging
import sys

from chopchat_wizard.server import WizardConfigError, build_server, resolve_settings


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="chopchat-wizard",
        description="ChopChat Wizard — knowledge-only MCP for IDE agents "
                    "(VS Code, Claude Code, Cursor, ...)",
    )
    parser.add_argument(
        "--api-key", default=None,
        help="ChopChat API key (nak_td_…) — or set CHOPCHAT_API_KEY",
    )
    parser.add_argument(
        "--gateway-url", default=None,
        help="Knowledge gateway base URL — default https://chopchat.ai; "
             "point at your self-hosted gateway "
             "(CHOPCHAT_GATEWAY_URL, e.g. http://localhost:8001)",
    )
    parser.add_argument(
        "--collection", default=None,
        help="Qdrant collection override (default: server-side default)",
    )
    parser.add_argument(
        "--name", default=None,
        help="Server name IDE clients display (default chopchat-wizard)",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)

    try:
        settings = resolve_settings(
            api_key=args.api_key,
            gateway_url=args.gateway_url,
            collection=args.collection,
            name=args.name,
        )
    except WizardConfigError as e:
        parser.error(str(e))

    server = build_server(
        api_key=settings["api_key"],
        gateway_url=settings["gateway_url"],
        collection=settings["collection"] or None,
        name=settings["name"],
    )
    server.run()  # stdio transport (fastmcp default)


if __name__ == "__main__":
    main()
