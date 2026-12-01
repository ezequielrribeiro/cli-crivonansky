"""Fachada do servidor MCP nativo do Crivonansky.

Shim de desenvolvimento: o OpenCode do usuário aponta para este arquivo na
raiz do repositório. O código vive em :mod:`crivonansky.mcp.server`; o
entrypoint instalado é ``python -m crivonansky.mcp``.

Teste sem cliente MCP: ``python mcp_server.py --selftest``.
"""

import os
import sys

_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
if os.path.isdir(_SRC):
    sys.path.insert(0, _SRC)

from crivonansky.mcp.server import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
