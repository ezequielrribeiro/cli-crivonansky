"""Venv de runtime do núcleo: lock, marker e instalação atômica.

Só roda quando as dependências base não estão disponíveis no interpretador
atual (checkout sem venv, executável stub). Instalações feitas por pip já vêm
com as deps e caem no caminho rápido.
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

from crivonansky import paths, version
from crivonansky.bootstrap.deps import BASE_REQUIREMENTS, missing_modules

MIN_PYTHON = (3, 10)
LOCK_NAME = ".lock"
LOCK_STALE_SECONDS = 900
LOCK_WAIT_SECONDS = 120
MARKER_NAME = "marker.json"
ENV_NO_BOOTSTRAP = "CRIVONANSKY_NO_BOOTSTRAP"
ENV_WHEELHOUSE = "CRIVONANSKY_WHEELHOUSE"


class BootstrapError(RuntimeError):
    """Falha ao preparar o runtime (mensagem pronta para o usuário)."""


def _venv_python(venv: Path) -> Path:
    if os.name == "nt":
        return venv / "Scripts" / "python.exe"
    return venv / "bin" / "python"


def _fingerprint() -> str:
    payload = {
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "platform": sys.platform,
        "sdk": version.__version__,
        "deps": list(BASE_REQUIREMENTS),
    }
    raw = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _marker_file() -> Path:
    return paths.runtime_dir() / MARKER_NAME


def _marker_ok(venv: Path) -> bool:
    if not _venv_python(venv).is_file():
        return False
    try:
        data = json.loads(_marker_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return data.get("fingerprint") == _fingerprint()


def runtime_status() -> dict:
    """Estado do venv de runtime (usado pelo ``crivonansky doctor``)."""
    venv = paths.runtime_dir() / "venv"
    return {
        "venv": str(venv),
        "marker": str(_marker_file()),
        "ready": _marker_ok(venv),
    }


class _Lock:
    def __init__(self, path: Path, timeout: float):
        self.path = path
        self.timeout = timeout

    def __enter__(self) -> "_Lock":
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                handle = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                with os.fdopen(handle, "w", encoding="utf-8") as fh:
                    fh.write(f"{os.getpid()} {time.time():.0f}\n")
                return self
            except FileExistsError:
                if self._stale():
                    self.path.unlink(missing_ok=True)
                    continue
                if time.monotonic() >= deadline:
                    raise BootstrapError(
                        "outra instalação do runtime está em andamento; "
                        "aguarde e tente novamente"
                    ) from None
                time.sleep(0.5)

    def _stale(self) -> bool:
        try:
            return time.time() - self.path.stat().st_mtime > LOCK_STALE_SECONDS
        except OSError:
            return False

    def __exit__(self, *exc) -> None:
        self.path.unlink(missing_ok=True)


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


def _pip_install(python: Path) -> None:
    wheelhouse = os.environ.get(ENV_WHEELHOUSE)
    base = [str(python), "-m", "pip", "install", "--disable-pip-version-check"]
    if wheelhouse:
        _run(
            base + ["--no-index", "--find-links", wheelhouse, *BASE_REQUIREMENTS],
            "instalar as dependências (offline)",
        )
        return
    _run(base + ["--upgrade", "pip"], "atualizar o pip")
    _run(base + list(BASE_REQUIREMENTS), "instalar as dependências")


def _build_runtime(venv: Path) -> None:
    runtime = paths.runtime_dir()
    runtime.mkdir(parents=True, exist_ok=True)
    tmp = runtime / f"venv.tmp-{os.getpid()}"
    shutil.rmtree(tmp, ignore_errors=True)
    print("[crivo] preparando o runtime (primeira execução)...", file=sys.stderr)
    try:
        _run([sys.executable, "-m", "venv", str(tmp)], "criar o venv de runtime")
        _pip_install(_venv_python(tmp))
        marker = {
            "fingerprint": _fingerprint(),
            "python": sys.version.split()[0],
            "created_at": int(time.time()),
            "requirements": list(BASE_REQUIREMENTS),
        }
        if venv.exists():
            shutil.rmtree(venv)
        tmp.replace(venv)
        _marker_file().write_text(
            json.dumps(marker, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def _reexec(python: Path, argv: list[str] | None) -> None:
    env = os.environ.copy()
    source_root = str(paths.app_dir())
    if paths.app_dir().name == "src":
        parts = [item for item in env.get("PYTHONPATH", "").split(os.pathsep) if item]
        if source_root not in parts:
            env["PYTHONPATH"] = os.pathsep.join([source_root, *parts])
    command = [str(python), "-m", "crivonansky", *(argv or [])]
    raise SystemExit(subprocess.call(command, env=env))


def ensure_runtime(argv: list[str] | None = None, *, timeout: float = LOCK_WAIT_SECONDS) -> None:
    """Garante as deps base; re-executa no venv de runtime quando necessário."""
    if os.environ.get(ENV_NO_BOOTSTRAP):
        return
    if sys.version_info < MIN_PYTHON:
        raise BootstrapError(
            "o Crivonansky exige Python 3.10+ "
            f"(atual: {sys.version.split()[0]})"
        )
    if not missing_modules():
        return

    venv = paths.runtime_dir() / "venv"
    current = Path(sys.executable).resolve()
    if current == _venv_python(venv).resolve():
        return

    if not _marker_ok(venv):
        paths.ensure_state_dir()
        paths.runtime_dir().mkdir(parents=True, exist_ok=True)
        with _Lock(paths.runtime_dir() / LOCK_NAME, timeout):
            if not _marker_ok(venv):
                _build_runtime(venv)

    _reexec(_venv_python(venv), argv)
