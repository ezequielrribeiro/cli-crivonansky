"""Diagnóstico do núcleo: Python, state dir, config, packs e runtime."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from crivonansky import paths, version
from crivonansky.bootstrap.deps import missing_modules
from crivonansky.bootstrap.runtime import MIN_PYTHON, runtime_status


def _check(checks: list[dict], status: str, label: str, detail: str = "") -> None:
    checks.append({"status": status, "label": label, "detail": detail})


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="crivonansky doctor")
    parser.add_argument("--json", action="store_true", help="saída em JSON")
    args = parser.parse_args(argv)

    checks: list[dict] = []

    python_ok = sys.version_info >= MIN_PYTHON
    _check(
        checks,
        "ok" if python_ok else "fail",
        "python",
        sys.version.split()[0]
        + ("" if python_ok else f" (exige {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+)"),
    )

    state = paths.state_dir()
    try:
        state.mkdir(parents=True, exist_ok=True)
        probe = state / ".write-test"
        probe.write_text("x", encoding="utf-8")
        probe.unlink()
        _check(checks, "ok", "state dir", str(state))
    except OSError as exc:
        _check(checks, "fail", "state dir", f"{state}: {exc}")

    config = paths.config_file()
    _check(
        checks,
        "ok" if config.is_file() else "warn",
        "config",
        str(config) if config.is_file() else f"ausente ({config}); rode: crivonansky migrate",
    )

    try:
        from crivonansky.plugins import check_duplicates, discover_packs

        entries = discover_packs()
        check_duplicates(entries)
        _check(checks, "ok", "packs", f"{len(entries)} descoberto(s)")
    except Exception as exc:  # noqa: BLE001 - diagnóstico nunca derruba
        _check(checks, "fail", "packs", str(exc))

    status = runtime_status()
    missing = missing_modules()
    if status["ready"]:
        _check(checks, "ok", "runtime", f"venv pronto ({status['venv']})")
    elif not missing:
        _check(
            checks,
            "ok",
            "runtime",
            "dependências já disponíveis no interpretador atual",
        )
    else:
        _check(
            checks,
            "warn",
            "runtime",
            f"venv será criado na primeira execução ({status['venv']})",
        )

    _check(
        checks,
        "ok" if not missing else "warn",
        "dependências base",
        "ok" if not missing else ", ".join(missing),
    )

    _check(checks, "ok", "versão", version.__version__)

    if args.json:
        print(json.dumps(checks, indent=2, ensure_ascii=False))
    else:
        for item in checks:
            print(f"[{item['status']:<4}] {item['label']}: {item['detail']}")

    return 0 if all(item["status"] != "fail" for item in checks) else 1
