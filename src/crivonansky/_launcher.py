"""Entry point do executável stub (PyInstaller).

Não congela a TUI nem os packs: localiza o Python, aponta o `src/` do checkout
(ou do diretório do executável) e delega para `python -m crivonansky`. O
bootstrap do runtime cuida das dependências na primeira execução.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def _python() -> str | None:
    base = _base_dir()
    names = ("python.exe", "python") if os.name == "nt" else ("python",)
    candidates = [
        base / "python" / name for name in names
    ] + [
        base / ".venv" / "Scripts" / "python.exe",
        base / ".venv" / "bin" / "python",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    for name in ("python", "python3", "py"):
        found = shutil.which(name)
        if found:
            return found
    return None


def main() -> int:
    base = _base_dir()
    env = os.environ.copy()

    source = base / "src"
    if source.is_dir():
        parts = [item for item in env.get("PYTHONPATH", "").split(os.pathsep) if item]
        if str(source) not in parts:
            env["PYTHONPATH"] = os.pathsep.join([str(source), *parts])

    packs = base / "packs"
    if packs.is_dir():
        env.setdefault("CRIVONANSKY_PACKS", str(packs))

    python = _python()
    if not python:
        print(
            "Python 3.10+ nao encontrado. Instale em https://www.python.org/downloads/",
            file=sys.stderr,
        )
        return 1

    return subprocess.call([python, "-m", "crivonansky", *sys.argv[1:]], env=env)


if __name__ == "__main__":
    raise SystemExit(main())
