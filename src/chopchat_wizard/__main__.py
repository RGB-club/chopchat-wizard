"""ChopChat Wizard - stdio entry point for MCP clients."""

from __future__ import annotations

import argparse
import logging
import os
import sys

from chopchat_wizard.server import (
    __version__,
    WizardConfigError,
    build_server,
    resolve_settings,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="chopchat-wizard",
        description="ChopChat Wizard - knowledge-only MCP for IDE agents "
                    "(VS Code, Claude Code, Cursor, ...)",
    )
    parser.add_argument(
        "--api-key", default=None,
        help="ChopChat API key (nak_td_...) - or set CHOPCHAT_API_KEY. "
             "Optional only with --local against a self-host gateway",
    )
    parser.add_argument(
        "--gateway-url", default=None,
        help="Knowledge gateway base URL - default the hosted gateway; "
             "point at your self-hosted gateway "
             "(CHOPCHAT_GATEWAY_URL, e.g. http://127.0.0.1:8001)",
    )
    parser.add_argument(
        "--collection", default=None,
        help="Qdrant collection override (default: server-side default)",
    )
    parser.add_argument(
        "--name", default=None,
        help="Server name IDE clients display (default chopchat-wizard)",
    )
    parser.add_argument(
        "--local", action="store_true",
        help="run keyless against a self-host gateway (it is open while it "
             "has no keys); never use this against the hosted gateway",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}",
        help="print the wizard version and exit",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.WARNING)

    try:
        settings = resolve_settings(
            api_key=args.api_key,
            gateway_url=args.gateway_url,
            collection=args.collection,
            name=args.name,
            require_key=not args.local,
        )
    except WizardConfigError as e:
        parser.error(str(e))

    if args.local:
        from urllib.parse import urlparse

        host = (urlparse(settings["gateway_url"]).hostname or "").lower()
        if host not in {"127.0.0.1", "localhost", "::1"}:
            print(
                "chopchat-wizard: warning: --local with a non-loopback gateway "
                f"({settings['gateway_url']}) - hosted gateways still require a key",
                file=sys.stderr,
            )

    # FastMCP's startup banner and PyPI update check are noise in an IDE log
    # (and an unexpected network call in an offline editor). Set before the
    # fastmcp import inside build_server.
    os.environ.setdefault("FASTMCP_SHOW_SERVER_BANNER", "false")
    os.environ.setdefault("FASTMCP_CHECK_FOR_UPDATES", "off")
    os.environ.setdefault("FASTMCP_LOG_LEVEL", "WARNING")
    os.environ.setdefault("FASTMCP_ENABLE_RICH_LOGGING", "false")

    server = build_server(
        api_key=settings["api_key"],
        gateway_url=settings["gateway_url"],
        collection=settings["collection"] or None,
        name=settings["name"],
    )
    server.run()  # stdio transport (fastmcp default)


if __name__ == "__main__":
    main()



