"""Venv de runtime por pack (``state/packs/<command>/venv``)."""

import json

import pytest

from crivonansky.packs import runtime


def test_paths_ficam_no_state(tmp_path, monkeypatch):
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path))

    assert runtime.venv_dir("demo") == tmp_path / "packs" / "demo" / "venv"
    assert runtime.python_path("demo").parent.name in ("Scripts", "bin")
    assert runtime.pack_venv_dir("demo") == runtime.venv_dir("demo")
    assert runtime.pack_python("demo") == str(runtime.python_path("demo"))


def test_current_exige_marker_atualizado(tmp_path, monkeypatch):
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path))
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("pyperclip\n", encoding="utf-8")

    assert runtime.current("demo", requirements) is False

    python = runtime.python_path("demo")
    python.parent.mkdir(parents=True)
    python.write_text("", encoding="utf-8")
    runtime.marker_path("demo").write_text(
        json.dumps(
            {"requirements_sha": runtime.requirements_fingerprint(requirements)}
        ),
        encoding="utf-8",
    )
    assert runtime.current("demo", requirements) is True

    requirements.write_text("sqlglot\n", encoding="utf-8")
    assert runtime.current("demo", requirements) is False


def test_ensure_nao_recria_quando_esta_atual(monkeypatch):
    monkeypatch.setattr(
        runtime, "current", lambda command, requirements=None: True
    )
    monkeypatch.setattr(
        runtime, "create_venv", lambda *a, **k: pytest.fail("não deveria recriar")
    )

    runtime.ensure_venv("demo", None)


def test_remove_venv(tmp_path, monkeypatch):
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path))
    venv = runtime.venv_dir("demo")
    venv.mkdir(parents=True)
    runtime.marker_path("demo").write_text("{}", encoding="utf-8")

    runtime.remove_venv("demo")

    assert not venv.exists()
    assert not runtime.marker_path("demo").exists()


def test_create_venv_uses_uv(tmp_path, monkeypatch):
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path))
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("sqlglot\n", encoding="utf-8")
    calls = {}

    def fake_venv(target, python=None):
        calls["venv"] = (str(target), python)
        target.mkdir(parents=True)

    def fake_install(python, reqs, **kwargs):
        calls["install"] = (str(python), str(reqs), kwargs)

    monkeypatch.setattr(runtime.uv, "venv", fake_venv)
    monkeypatch.setattr(runtime.uv, "pip_install", fake_install)
    monkeypatch.setattr(runtime.uv, "version", lambda: "0.13")

    runtime.create_venv("demo", requirements)

    assert "venv" in calls
    assert "install" in calls
    assert runtime.installed("demo") is False  # fake não cria o python
