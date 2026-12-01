"""Bootstrap do runtime: deps base, marker, lock e re-execução."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest

from crivonansky.bootstrap import deps, runtime

ROOT = Path(__file__).resolve().parents[1]


def test_base_requirements_match_pyproject():
    tomllib = pytest.importorskip("tomllib")
    with (ROOT / "pyproject.toml").open("rb") as fh:
        data = tomllib.load(fh)

    assert list(deps.BASE_REQUIREMENTS) == data["project"]["dependencies"]


def test_ensure_runtime_is_noop_with_deps(monkeypatch, tmp_path):
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path))
    monkeypatch.delenv("CRIVONANSKY_NO_BOOTSTRAP", raising=False)
    monkeypatch.setattr(runtime, "missing_modules", lambda: [])
    monkeypatch.setattr(
        runtime, "_reexec", lambda *a, **k: pytest.fail("não deveria reexecutar")
    )

    runtime.ensure_runtime([])


def test_ensure_runtime_skips_with_env_flag(monkeypatch, tmp_path):
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path))
    monkeypatch.setenv("CRIVONANSKY_NO_BOOTSTRAP", "1")
    monkeypatch.setattr(
        runtime, "missing_modules", lambda: pytest.fail("não deveria checar")
    )

    runtime.ensure_runtime([])


def test_ensure_runtime_reexecs_when_runtime_is_ready(monkeypatch, tmp_path):
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path))
    monkeypatch.delenv("CRIVONANSKY_NO_BOOTSTRAP", raising=False)
    monkeypatch.setattr(runtime, "missing_modules", lambda: ["rich"])
    monkeypatch.setattr(runtime, "_marker_ok", lambda venv: True)
    monkeypatch.setattr(runtime, "_venv_python", lambda venv: tmp_path / "python")
    calls = {}

    def fake_reexec(python, argv):
        calls["argv"] = argv
        raise SystemExit(0)

    monkeypatch.setattr(runtime, "_reexec", fake_reexec)

    with pytest.raises(SystemExit):
        runtime.ensure_runtime(["/help"])

    assert calls["argv"] == ["/help"]


def test_ensure_runtime_builds_then_reexecs(monkeypatch, tmp_path):
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path))
    monkeypatch.delenv("CRIVONANSKY_NO_BOOTSTRAP", raising=False)
    monkeypatch.setattr(runtime, "missing_modules", lambda: ["rich"])
    monkeypatch.setattr(runtime, "_marker_ok", lambda venv: False)
    monkeypatch.setattr(runtime, "_venv_python", lambda venv: tmp_path / "python")
    built = {}

    def fake_build(venv):
        built["venv"] = venv

    monkeypatch.setattr(runtime, "_build_runtime", fake_build)
    monkeypatch.setattr(runtime, "_reexec", lambda *a: (_ for _ in ()).throw(SystemExit(0)))

    with pytest.raises(SystemExit):
        runtime.ensure_runtime([])

    assert built["venv"].name == "venv"


def test_lock_recovers_from_a_stale_file(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime, "LOCK_STALE_SECONDS", 1)
    lock = tmp_path / ".lock"
    lock.write_text("outro pid", encoding="utf-8")
    old = time.time() - 10
    os.utime(lock, (old, old))

    with runtime._Lock(lock, timeout=0.1):
        assert lock.is_file()

    assert not lock.exists()


def test_fingerprint_changes_with_version(monkeypatch):
    first = runtime._fingerprint()
    monkeypatch.setattr(runtime.version, "__version__", "9.9.9")
    assert runtime._fingerprint() != first
