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
    assert find["where"] == ["src"]

    excludes = " ".join(find["exclude"])
    assert ".venv" in excludes
    assert "vendor" in excludes


def test_shims_de_dev_nao_sao_empacotados(pyproject):
    """mcp_server.py/api_server.py servem só ao repo; o wheel não os leva."""
    py_modules = pyproject["tool"]["setuptools"].get("py-modules", [])

    assert "mcp_server" not in py_modules
    assert "api_server" not in py_modules
    assert (ROOT / "mcp_server.py").is_file()
    assert (ROOT / "api_server.py").is_file()


def test_scripts_apontam_para_modulos_reais(pyproject):
    for target in pyproject["project"]["scripts"].values():
        module_path, _, attr = target.partition(":")
        assert hasattr(import_module(module_path), attr), target


def test_pack_mapper_package_data_cobre_a_fixture():
    """A fixture do mapper é package-data do pack, não do núcleo."""
    with (ROOT / "packs" / "mapper" / "pyproject.toml").open("rb") as fh:
        data = tomllib.load(fh)
    patterns = data["tool"]["setuptools"]["package-data"][
        "crivonansky_pack_mapper"
    ]
    base = ROOT / "packs" / "mapper" / "src" / "crivonansky_pack_mapper"

    matched = {
        path
        for pattern in patterns
        for path in base.glob(pattern)
        if path.is_file()
    }
    expected = {path for path in (base / "fixture").rglob("*") if path.is_file()}

    missing = sorted(str(path.relative_to(base)) for path in expected - matched)
    assert not missing, f"fixture fora do wheel: {missing[:10]}"


def _requirement_name(line: str) -> str:
    line = line.split("#", 1)[0].strip()
    for separator in ("==", ">=", "<=", "~=", "!=", ">", "<", "["):
        line = line.split(separator, 1)[0]
    return line.strip().lower()


def test_portable_requirements_cobrem_nucleo_e_mapper():
    from crivonansky.bootstrap.deps import BASE_REQUIREMENTS

    text = (ROOT / "requirements-portable.txt").read_text(encoding="utf-8")
    names = {
        _requirement_name(line)
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }

    for requirement in BASE_REQUIREMENTS:
        assert _requirement_name(requirement) in names, requirement
    assert {"sqlglot", "pyperclip"} <= names


def test_artefatos_da_portatil_existem():
    assert (ROOT / "mcp_server.py").is_file()
    assert (ROOT / "requirements-portable.txt").is_file()
    assert (ROOT / "scripts" / "setup_portable.ps1").is_file()

