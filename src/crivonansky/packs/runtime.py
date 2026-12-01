"""Venv de runtime por pack (isolado em ``state/packs/<command>/venv``).

Um pack declara ``runtime: "venv"`` e um ``requirements.txt``. O ``/pack install``
cria o venv; os handlers usam :func:`pack_python` para rodar subprocessos com o
interpretador do pack.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from crivonansky import paths
from crivonansky.bootstrap.runtime import BootstrapError

MARKER = "runtime.json"
ENV_WHEELHOUSE = "CRIVONANSKY_WHEELHOUSE"


def venv_dir(command: str) -> Path:
    return paths.packs_store_dir() / command / "venv"


def python_path(command: str) -> Path:
    if os.name == "nt":
        return venv_dir(command) / "Scripts" / "python.exe"
    return venv_dir(command) / "bin" / "python"


def pack_python(command: str) -> str:
    """Interpretador do venv do pack, pronto para ``subprocess``."""
    return str(python_path(command))


def pack_venv_dir(command: str) -> Path:
    return venv_dir(command)


def installed(command: str) -> bool:
    return python_path(command).is_file()


def marker_path(command: str) -> Path:
    return paths.packs_store_dir() / command / MARKER


def requirements_fingerprint(requirements: str | Path | None) -> str:
    path = Path(requirements) if requirements else None
    if path is None or not path.is_file():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def current(command: str, requirements: str | Path | None = None) -> bool:
    """Venv existe e o marker corresponde ao requirements atual?"""
    if not installed(command):
        return False
    try:
        data = json.loads(marker_path(command).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return data.get("requirements_sha") == requirements_fingerprint(requirements)


def status(command: str, requirements: str | Path | None = None) -> dict:
    return {
        "command": command,
        "venv": str(venv_dir(command)),
        "python": str(python_path(command)),
        "installed": installed(command),
        "current": current(command, requirements),
    }


def _run(command: list[str], what: str) -> None:
    try:
        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as exc:
        raise BootstrapError(f"falha ao {what}: {exc}") from exc
    if process.returncode != 0:
        detail = (process.stderr or process.stdout or "").strip()[-1200:]
        raise BootstrapError(f"falha ao {what}: {detail}")


def create_venv(
    command: str,
    requirements: str | Path | None,
    *,
    python: str | None = None,
    offline: bool = False,
) -> Path:
    """Cria o venv de forma atômica e instala o ``requirements.txt``."""
    target = venv_dir(command)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f"venv.tmp-{os.getpid()}")
    shutil.rmtree(tmp, ignore_errors=True)
    base = python or sys.executable
    try:
        _run([base, "-m", "venv", str(tmp)], f"criar o venv do /{command}")
        pip = [
            str(tmp / ("Scripts" if os.name == "nt" else "bin")
                / ("python.exe" if os.name == "nt" else "python")),
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
        ]
        path = Path(requirements) if requirements else None
        if path is not None and path.is_file():
            install = pip + ["-r", str(path)]
            wheelhouse = os.environ.get(ENV_WHEELHOUSE)
            if offline:
                install = pip + ["--no-index"]
                if wheelhouse:
                    install += ["--find-links", wheelhouse]
                install += ["-r", str(path)]
            _run(install, f"instalar as dependências do /{command}")
        if target.exists():
            shutil.rmtree(target)
        tmp.replace(target)
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise

    marker = {
        "command": command,
        "requirements": str(requirements) if requirements else "",
        "requirements_sha": requirements_fingerprint(requirements),
        "python": sys.version.split()[0],
        "created_at": int(time.time()),
    }
    marker_path(command).write_text(
        json.dumps(marker, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return target


def ensure_venv(
    command: str,
    requirements: str | Path | None,
    *,
    python: str | None = None,
    offline: bool = False,
    force: bool = False,
) -> Path:
    """Garante o venv do pack; reutiliza quando o marker está atualizado."""
    if not force and current(command, requirements):
        return venv_dir(command)
    return create_venv(
        command, requirements, python=python, offline=offline
    )


def remove_venv(command: str) -> None:
    shutil.rmtree(venv_dir(command), ignore_errors=True)
    marker_path(command).unlink(missing_ok=True)


__all__ = [
    "MARKER",
    "create_venv",
    "current",
    "ensure_venv",
    "installed",
    "marker_path",
    "pack_python",
    "pack_venv_dir",
    "python_path",
    "remove_venv",
    "requirements_fingerprint",
    "status",
    "venv_dir",
]
