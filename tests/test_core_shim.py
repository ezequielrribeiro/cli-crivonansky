"""O shim ``core`` deve devolver exatamente os módulos ``crivonansky``."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def test_alias_e_o_mesmo_objeto():
    from core.packs import manifest as legacy
    from crivonansky.packs import manifest as real

    assert legacy is real
    assert legacy.PackManifest is real.PackManifest


def test_aliases_aninhados():
    from core.run import task as legacy
    from crivonansky.run import task as real

    assert legacy is real


def test_shim_avisa():
    """Aviso de depreciação: em subprocesso, porque só dispara uma vez por processo."""
    root = Path(__file__).resolve().parents[1]
    code = (
        "import warnings\n"
        "with warnings.catch_warnings(record=True) as caught:\n"
        "    warnings.simplefilter('always')\n"
        "    import core.packs.manifest  # noqa: F401\n"
        "assert any(issubclass(w.category, DeprecationWarning) for w in caught), caught\n"
    )
    env = {**os.environ, "PYTHONPATH": str(root / "src")}
    subprocess.run([sys.executable, "-c", code], cwd=root, env=env, check=True)
