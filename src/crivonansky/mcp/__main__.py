"""Entrypoint do MCP: ``python -m crivonansky.mcp``."""

from crivonansky.mcp.server import main

if __name__ == "__main__":
    raise SystemExit(main())
