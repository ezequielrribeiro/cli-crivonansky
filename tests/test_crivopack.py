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
    manifest = json.loads(
        (ROOT / "packs" / "llm" / "crivonansky-pack.json").read_text(encoding="utf-8")
    )
    assert data["version"] == manifest["version"]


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


def test_dev_venv_handler_exige_runtime_venv(tmp_path):
    from crivonansky_pack_dev.handlers import venv as dev_venv

    pack = tmp_path / "demo"
    pack.mkdir()
    (pack / "crivonansky-pack.json").write_text(
        json.dumps(
            {"command": "demo", "package": "demo_pkg", "entry": "demo_pkg.pack:PACK"}
        ),
        encoding="utf-8",
    )

    ok, data = dev_venv.run(
        None, {"name": str(pack), "force": False, "offline": False}
    )

    assert ok is False
    assert "runtime=venv" in data["error"]


def test_dev_venv_cria_com_requirements(tmp_path, monkeypatch):
    from crivonansky_pack_dev.handlers import venv as dev_venv

    pack = tmp_path / "demo"
    pack.mkdir()
    (pack / "crivonansky-pack.json").write_text(
        json.dumps(
            {
                "command": "demo",
                "runtime": "venv",
                "requirements": "requirements.txt",
            }
        ),
        encoding="utf-8",
    )
    (pack / "requirements.txt").write_text("pyperclip\n", encoding="utf-8")
    calls = {}

    def fake(command, requirements, **kwargs):
        calls.update(
            command=command, requirements=str(requirements), **kwargs
        )
        return tmp_path / "venv"

    monkeypatch.setattr(dev_venv.pack_runtime, "ensure_venv", fake)
    monkeypatch.setattr(
        dev_venv.pack_runtime, "python_path", lambda c: tmp_path / "venv" / "python"
    )

    ok, data = dev_venv.run(
        None, {"name": str(pack), "force": True, "offline": True}
    )

    assert ok is True
    assert calls["command"] == "demo"
    assert calls["force"] is True and calls["offline"] is True
    assert data["python"].endswith("python")


def test_build_inclui_skills_extras(tmp_path):
    pack = tmp_path / "demo"
    package = pack / "src" / "demo_pkg"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (pack / "crivonansky-pack.json").write_text(
        json.dumps(
            {
                "command": "demo",
                "package": "demo_pkg",
                "entry": "demo_pkg.pack:PACK",
                "skills": ["crivonansky-demo"],
                "source_root": "src",
            }
        ),
        encoding="utf-8",
    )
    skill = pack / "skills" / "crivonansky-demo"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        "---\nname: crivonansky-demo\ndescription: demo\n---\n",
        encoding="utf-8",
    )

    archive = crivopack.build(pack, tmp_path / "demo.crivopack")

    with zipfile.ZipFile(archive) as zipped:
        names = zipped.namelist()
        meta = json.loads(zipped.read("pack.json"))

    assert meta["skills"] == ["crivonansky-demo"]
    assert "skills/crivonansky-demo/SKILL.md" in names


def test_build_inclui_arquivos_de_apoio_da_raiz(tmp_path):
    pack = tmp_path / "demo"
    package = pack / "src" / "demo_pkg"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (pack / "crivonansky-pack.json").write_text(
        json.dumps(
            {
                "command": "demo",
                "package": "demo_pkg",
                "entry": "demo_pkg.pack:PACK",
                "runtime": "venv",
                "source_root": "src",
            }
        ),
        encoding="utf-8",
    )
    (pack / "requirements.txt").write_text("pyperclip\n", encoding="utf-8")
    (pack / "install.ps1").write_text("# setup\n", encoding="utf-8")

    archive = crivopack.build(pack, tmp_path / "demo.crivopack")

    with zipfile.ZipFile(archive) as zipped:
        names = zipped.namelist()

    assert "pack.json" in names
    assert "requirements.txt" in names
    assert "install.ps1" in names
    assert "demo_pkg/__init__.py" in names
