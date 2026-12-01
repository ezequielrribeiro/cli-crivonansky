"""Guarda-corpo do empacotamento (W0).

Valida o ``pyproject.toml`` contra o que de fato existe no repositório, para que
uma config de build divergente falhe no teste e não no ``python -m build``:

* nada de ``.venv`` (179 MB) nem ``vendor/`` dentro do wheel;
* ``py-modules`` e entry points apontando para arquivos/módulos reais;
* ``package-data`` cobrindo 100% da fixture do mapper.
"""

from __future__ import annotations

from importlib import import_module
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# tomllib só existe a partir do 3.11; a matriz de CI usa 3.12+.
tomllib = pytest.importorskip("tomllib")


@pytest.fixture(scope="module")
def pyproject() -> dict:
    with (ROOT / "pyproject.toml").open("rb") as fh:
        return tomllib.load(fh)


def test_build_backend_e_versao_unica(pyproject):
    assert pyproject["build-system"]["build-backend"] == "setuptools.build_meta"

    attr = pyproject["tool"]["setuptools"]["dynamic"]["version"]["attr"]
    module_path, _, name = attr.rpartition(".")
    assert hasattr(import_module(module_path), name)


def test_descoberta_nao_leva_venv_nem_vendor(pyproject):
    find = pyproject["tool"]["setuptools"]["packages"]["find"]

    # ``namespaces = true`` (default do pyproject) arrastaria .venv e vendor.
    assert find["namespaces"] is False

    excludes = " ".join(find["exclude"])
    assert ".venv" in excludes
    assert "vendor" in excludes


def test_modulos_da_raiz_existem(pyproject):
    for name in pyproject["tool"]["setuptools"]["py-modules"]:
        assert (ROOT / f"{name}.py").is_file(), f"py-module ausente: {name}.py"


def test_scripts_apontam_para_modulos_reais(pyproject):
    for target in pyproject["project"]["scripts"].values():
        module_path, _, attr = target.partition(":")
        assert hasattr(import_module(module_path), attr), target


def test_package_data_cobre_a_fixture(pyproject):
    patterns = pyproject["tool"]["setuptools"]["package-data"][
        "commands.complements.mapper"
    ]
    base = ROOT / "commands" / "complements" / "mapper"

    matched = {
        path
        for pattern in patterns
        for path in base.glob(pattern)
        if path.is_file()
    }
    expected = {path for path in (base / "fixture").rglob("*") if path.is_file()}

    missing = sorted(str(path.relative_to(base)) for path in expected - matched)
    assert not missing, f"fixture fora do wheel: {missing[:10]}"
