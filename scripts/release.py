"""Monta a release: núcleo, .crivopack dos packs, exe opcional e SHA256SUMS.

Os packs NÃO são distribuídos em pip: o único formato publicado é o ``.crivopack``
(instalado por ``/pack install``, sem pip). O núcleo continua com wheel + sdist.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from crivonansky.crivopack import build as build_crivopack  # noqa: E402
from crivonansky.version import __version__  # noqa: E402

META = "crivonansky-pack.json"


def _run(command: list[str], cwd: Path) -> None:
    print("+", " ".join(command), flush=True)
    subprocess.run(command, cwd=str(cwd), check=True)


def build_core(python: str, dest: Path) -> None:
    _run([python, "-m", "build", "--outdir", str(dest)], ROOT)


def build_packs(dest: Path) -> None:
    """Gera somente os ``.crivopack`` (packs não são publicados em pip)."""
    for meta_file in sorted((ROOT / "packs").glob(f"*/{META}")):
        pack = meta_file.parent
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        version = str(meta.get("version") or "0.0.0")
        command = str(meta.get("command") or pack.name)
        archive = dest / f"{command}-{version}.crivopack"
        build_crivopack(pack, archive)
        print(f"crivopack: {archive.name}", flush=True)


def build_exe(dest: Path) -> Path | None:
    if os.name != "nt":
        print("aviso: .exe só é gerado no Windows; seguindo sem ele", flush=True)
        return None
    script = ROOT / "scripts" / "build_exe.ps1"
    _run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
            "-Python",
            sys.executable,
            "-Out",
            str(dest),
        ],
        ROOT,
    )
    target = dest / "Crivonansky.exe"
    return target if target.is_file() else None


def build_portable(dest: Path) -> Path | None:
    """Zip portátil: exe + launcher + src/ + packs/ (exige Python 3.10+)."""
    exe = dest / "Crivonansky.exe"
    if not exe.is_file():
        print("aviso: sem Crivonansky.exe; pacote portátil não gerado", flush=True)
        return None
    target = dest / f"crivonansky-{__version__}-portable.zip"
    skip = {"__pycache__", "build", "dist", ".venv", "vendor", "workspace", ".pytest_cache"}

    def add(archive: zipfile.ZipFile, path: Path, arcname: str) -> None:
        if any(part in skip for part in path.parts):
            return
        if any(part.endswith((".egg-info", ".dist-info")) for part in path.parts):
            return
        if path.is_file() and path.suffix not in (".pyc", ".pyo"):
            archive.write(path, arcname)

    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(exe, "Crivonansky.exe")
        archive.write(ROOT / "crivonansky.cmd", "crivonansky.cmd")
        archive.write(ROOT / "mcp_server.py", "mcp_server.py")
        archive.write(ROOT / "requirements-portable.txt", "requirements-portable.txt")
        archive.write(ROOT / "scripts" / "setup_portable.ps1", "setup.ps1")
        for path in sorted((ROOT / "src" / "crivonansky").rglob("*")):
            add(archive, path, path.relative_to(ROOT).as_posix())
        for pack in sorted((ROOT / "packs").iterdir()):
            if not pack.is_dir():
                continue
            for path in sorted(pack.rglob("*")):
                add(archive, path, path.relative_to(ROOT).as_posix())

    print(f"portable: {target.name}", flush=True)
    return target


def checksums(dest: Path) -> Path:
    lines = []
    for path in sorted(dest.iterdir()):
        if path.is_file() and path.name != "SHA256SUMS":
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            lines.append(f"{digest}  {path.name}")
    target = dest / "SHA256SUMS"
    target.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="scripts/release.py")
    parser.add_argument("--python", default=sys.executable, help="interpretador do build")
    parser.add_argument("--out", default="dist", help="diretório de artefatos")
    parser.add_argument("--clean", action="store_true", help="limpa o destino antes")
    parser.add_argument("--skip-core", action="store_true")
    parser.add_argument("--skip-packs", action="store_true")
    parser.add_argument("--exe", action="store_true", help="gera o stub Crivonansky.exe")
    parser.add_argument(
        "--portable",
        action="store_true",
        help="com --exe, gera crivonansky-<ver>-portable.zip (exe + src + packs)",
    )
    args = parser.parse_args(argv)

    dest = (ROOT / args.out).resolve()
    if args.clean and dest.is_dir():
        for item in dest.iterdir():
            shutil.rmtree(item) if item.is_dir() else item.unlink()
    dest.mkdir(parents=True, exist_ok=True)

    print(f"crivonansky {__version__} -> {dest}", flush=True)
    if not args.skip_core:
        build_core(args.python, dest)
    if not args.skip_packs:
        build_packs(dest)
    if args.exe:
        exe = build_exe(dest)
        if exe:
            print(f"exe: {exe.name}", flush=True)
            if args.portable:
                build_portable(dest)

    sums = checksums(dest)
    print(f"checksums: {sums}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
