"""Formato ``.crivopack``: montar e instalar sem pip."""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest

from crivonansky import crivopack

ROOT = Path(__file__).resolve().parents[1]


def test_build_archive_has_store_layout(tmp_path):
    archive = crivopack.build(ROOT / "packs" / "llm", tmp_path / "llm.crivopack")

    with zipfile.ZipFile(archive) as zipped:
        meta = json.loads(zipped.read("pack.json"))
        names = zipped.namelist()

    assert meta["command"] == "llm"
    assert meta["source_root"] == ""
    assert "crivonansky_pack_llm/pack.py" in names
    assert not any("__pycache__" in name for name in names)


def test_archive_installs_into_the_store(tmp_path, monkeypatch):
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("CRIVONANSKY_PACKS", raising=False)
    archive = crivopack.build(ROOT / "packs" / "llm", tmp_path / "llm.crivopack")

    from crivonansky.commands import pack_handlers as handlers
    from crivonansky.plugins import discover_packs

    try:
        ok, data = handlers.install(None, {"ref": str(archive)})
        assert ok is True, data
        assert data["command"] == "llm"

        commands = [
            entry.command
            for entry in discover_packs(
                include_builtins=False, include_entrypoints=False
            )
        ]
        assert "llm" in commands
    finally:
        for name in list(sys.modules):
            if name == "crivonansky_pack_llm" or name.startswith("crivonansky_pack_llm."):
                del sys.modules[name]


def test_missing_metadata_fails(tmp_path):
    with pytest.raises(ValueError):
        crivopack.build(tmp_path, tmp_path / "x.crivopack")


def test_build_skips_egg_info(tmp_path):
    pack = tmp_path / "demo"
    package = pack / "src" / "demo_pkg"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    egg = pack / "src" / "demo_pkg.egg-info"
    egg.mkdir()
    (egg / "entry_points.txt").write_text("[crivonansky.packs]\n", encoding="utf-8")
    (pack / "crivonansky-pack.json").write_text(
        json.dumps(
            {
                "command": "demo",
                "package": "demo_pkg",
                "entry": "demo_pkg.pack:PACK",
                "source_root": "src",
            }
        ),
        encoding="utf-8",
    )

    archive = crivopack.build(pack, tmp_path / "demo.crivopack")

    with zipfile.ZipFile(archive) as zipped:
        names = zipped.namelist()

    assert "demo_pkg/__init__.py" in names
    assert not any("egg-info" in name for name in names)


def test_dev_pack_builds_archive_for_a_repo_pack(tmp_path, monkeypatch):
    from crivonansky_pack_dev.handlers import pack as dev_pack

    monkeypatch.chdir(ROOT)
    out = tmp_path / "llm.crivopack"

    ok, data = dev_pack.run(None, {"name": "llm", "out": str(out), "force": False})

    assert ok is True, data
    assert out.is_file()
    assert data["command"] == "llm"
    assert data["version"] == "0.1.0"


def test_dev_pack_rejects_missing_pack(tmp_path, monkeypatch):
    from crivonansky_pack_dev.handlers import pack as dev_pack

    monkeypatch.chdir(tmp_path)
    ok, data = dev_pack.run(
        None,
        {
            "name": "nao-existe",
            "out": str(tmp_path / "x.crivopack"),
            "force": False,
        },
    )

    assert ok is False
    assert "não encontrado" in data["error"]
