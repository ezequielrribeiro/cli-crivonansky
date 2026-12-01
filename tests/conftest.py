"""Setup dos testes: descobre os packs do repositório a partir de ``packs/``.

Cada pacote em ``packs/<nome>/`` é um projeto independente (``pyproject.toml`` +
``crivonansky-pack.json`` + ``src/``). Em desenvolvimento ele é descoberto pelo
mesmo caminho do store, sem precisar instalar wheel.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "packs"

os.environ.setdefault("CRIVONANSKY_PACKS", str(PACKS))

if PACKS.is_dir():
    for item in sorted(PACKS.iterdir()):
        source = item / "src"
        if (item / "crivonansky-pack.json").is_file() and source.is_dir():
            if str(source) not in sys.path:
                sys.path.insert(0, str(source))
