"""One-shot da W1: reescreve imports core.*/tui_* -> crivonansky.*. Remover depois."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP = {".venv", "vendor", "build", "dist", "__pycache__", ".git"}

IMPORT = re.compile(r"^(\s*(?:from|import)\s+)core(?=[.\s])", re.M)
STRING = re.compile(r"""(["'])core\.""")
TUI = re.compile(r"^(\s*(?:from|import)\s+)(tui_app|tui_log|tui_logo)\b", re.M)
TUI_MAP = {
    "tui_app": "crivonansky.cli.app",
    "tui_log": "crivonansky.cli.log",
    "tui_logo": "crivonansky.cli.logo",
}


def rewrite(text: str) -> str:
    text = IMPORT.sub(r"\1crivonansky", text)
    text = STRING.sub(r"\1crivonansky.", text)
    return TUI.sub(lambda m: m.group(1) + TUI_MAP[m.group(2)], text)


def main() -> int:
    changed = 0
    for path in ROOT.rglob("*.py"):
        if SKIP & set(path.parts):
            continue
        try:
            original = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            print(f"skip (nao-utf8): {path}", file=sys.stderr)
            continue
        updated = rewrite(original)
        if updated != original:
            path.write_text(updated, encoding="utf-8", newline="\n")
            changed += 1
    print(f"{changed} arquivo(s) atualizados")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
