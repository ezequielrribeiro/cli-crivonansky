"""Fachada do servidor MCP nativo do Crivonansky.

Shim de desenvolvimento **e da distribuição portátil**: o OpenCode aponta para
este arquivo. O código vive em :mod:`crivonansky.mcp.server`; o entrypoint
instalado é ``python -m crivonansky.mcp``.

Além de inserir ``src/`` no ``sys.path``, exporta ``PYTHONPATH`` e
``CRIVONANSKY_PACKS`` no ambiente para que o subprocesso do CLI (``python -m
crivonansky``) enxergue o núcleo e os packs do mesmo diretório.

Teste sem cliente MCP: ``python mcp_server.py --selftest``.
"""

import os
import sys

_ROOT = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_ROOT, "src")

if os.path.isdir(_SRC):
    if _SRC not in sys.path:
        sys.path.insert(0, _SRC)

    parts = [item for item in os.environ.get("PYTHONPATH", "").split(os.pathsep) if item]
    if _SRC not in parts:
        os.environ["PYTHONPATH"] = os.pathsep.join([_SRC, *parts])

_PACKS = os.path.join(_ROOT, "packs")
if os.path.isdir(_PACKS):
    os.environ.setdefault("CRIVONANSKY_PACKS", _PACKS)

from crivonansky.mcp.server import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
