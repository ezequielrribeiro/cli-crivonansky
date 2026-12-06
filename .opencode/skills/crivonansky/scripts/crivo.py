#!/usr/bin/env python
"""Executa o CLI do Crivonansky a partir da skill.

Uso:
    python scripts/crivo.py /mapper run code:brief --path src

Resolve o binário em runtime e encaminha stdout/stderr/exit code.
"""

from __future__ import annotations

import subprocess
import sys

from discover import discover


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    command = [*discover()["cli"], *args]
    return subprocess.call(command)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
