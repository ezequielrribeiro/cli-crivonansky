"""``/pack``: instalar, listar, remover, diagnosticar e classificar no MCP."""

from __future__ import annotations

import json
import textwrap
import zipfile

import pytest

from crivonansky import paths
from crivonansky.commands import pack_handlers as handlers


def test_rmtree_handles_readonly_files(tmp_path):
    import os
    import stat

    target = tmp_path / "vendor" / ".git" / "objects"
    target.mkdir(parents=True)
    file = target / "pack.idx"
    file.write_text("x", encoding="utf-8")
    os.chmod(file, stat.S_IREAD)

    handlers._rmtree(tmp_path / "vendor")

    assert not (tmp_path / "vendor").exists()
from crivonansky.mcp.policy import classify
from crivonansky.plugins import discover_packs

PACK_SOURCE = textwrap.dedent(
    '''
    from crivonansky.packs.args import Option
    from crivonansky.packs.manifest import PackManifest, SubCommand

    PACK = PackManifest(
        COMMAND="{command}",
        DESCRIPTION="pack de teste",
        SUBS={{
            "run": SubCommand(
                "", "{package}.handlers:run", options=(Option("x"),)
            )
        }},
    )
    '''
)


def build_archive(
    tmp_path, command="demo", package="crivo_demo", api=">=2,<3", runtime=""
):
    path = tmp_path / f"{command}.crivopack"
    meta = {
        "command": command,
        "package": package,
        "entry": f"{package}.pack:PACK",
        "api": api,
        "version": "0.1.0",
        "description": "pack de teste",
    }
    if runtime:
        meta["runtime"] = runtime
        meta["requirements"] = "requirements.txt"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("pack.json", json.dumps(meta))
        archive.writestr(f"{package}/__init__.py", "")
        archive.writestr(
            f"{package}/pack.py",
            PACK_SOURCE.format(command=command, package=package),
        )
        archive.writestr(
            f"{package}/handlers.py",
            "def run(pack, parsed):\n    return True, {'args': dict(parsed)}\n",
        )
        if runtime:
            archive.writestr("requirements.txt", "pyperclip\n")
    return path


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("CRIVONANSKY_HOME", str(tmp_path))
    monkeypatch.delenv("CRIVONANSKY_PACKS", raising=False)
    yield tmp_path
    _cleanup(tmp_path)

def _cleanup(root):
    import importlib
    import sys

    # Só os packs criados por estes testes; apagar outros crivonansky_pack_*
    # invalidaria módulos já importados por outros arquivos de teste.
    for name in list(sys.modules):
        if name.startswith("crivo_") or name.startswith("crivonansky_pack_demo"):
            del sys.modules[name]
    prefix = str(root)
    sys.path[:] = [item for item in sys.path if not item.startswith(prefix)]
    importlib.invalidate_caches()


def installed_commands():
    return [
        entry.command
        for entry in discover_packs(
            include_builtins=False, include_entrypoints=False
        )
    ]


def test_install_archive_and_list(home, tmp_path, capsys):
    archive = build_archive(tmp_path)

    ok, data = handlers.install(None, {"ref": str(archive)})

    assert ok is True
    assert data["command"] == "demo"
    assert data["origin"] == "store"
    assert (paths.packs_store_dir() / "demo" / "pack.json").is_file()
    assert installed_commands() == ["demo"]

    capsys.readouterr()  # descarta a saída do install
    ok, listed = handlers.list_(None, {"json": True})
    payload = json.loads(capsys.readouterr().out)

    assert ok is True and listed["count"] >= 1
    assert any(item["command"] == "demo" for item in payload)


def test_install_requires_force_to_replace(home, tmp_path):
    archive = build_archive(tmp_path)

    assert handlers.install(None, {"ref": str(archive)})[0] is True
    ok, data = handlers.install(None, {"ref": str(archive)})
    assert ok is False and "já instalado" in data["error"]

    ok, _ = handlers.install(None, {"ref": str(archive), "force": True})
    assert ok is True


def test_install_rejects_unknown_reference(home):
    ok, data = handlers.install(None, {"ref": "nao-existe.xyz"})

    assert ok is False
    assert "não reconhecida" in data["error"]


def test_install_runs_the_pack_handlers(home, tmp_path):
    from crivonansky.packs.dispatch import PackCommand

    archive = build_archive(tmp_path)
    assert handlers.install(None, {"ref": str(archive)})[0] is True

    entry = next(
        entry for entry in discover_packs() if entry.command == "demo"
    )
    ok, data = PackCommand(entry.manifest).execute(["run", "--x", "valor"])

    assert ok is True
    assert data == {"args": {"x": "valor"}}


def test_remove_and_purge_state(home, tmp_path):
    archive = build_archive(tmp_path)
    assert handlers.install(None, {"ref": str(archive)})[0] is True

    state = paths.pack_state_dir("demo")
    state.mkdir(parents=True)
    (state / "knowledge.txt").write_text("x", encoding="utf-8")

    ok, data = handlers.remove(None, {"name": "demo", "purge": True})

    assert ok is True and data["origin"] == "store"
    assert not (paths.packs_store_dir() / "demo").exists()
    assert not state.exists()
    assert installed_commands() == []


def test_remove_unknown_pack_fails(home):
    ok, data = handlers.remove(None, {"name": "fantasma"})

    assert ok is False
    assert "não encontrado" in data["error"]


def test_doctor_reports_api_mismatch(home, tmp_path, capsys):
    archive = build_archive(tmp_path, api=">=99")
    assert handlers.install(None, {"ref": str(archive)})[0] is True

    ok, data = handlers.doctor(None, {})

    assert ok is False
    assert any("api" in problem for problem in data["problems"])


def test_doctor_is_clean_for_a_valid_pack(home, tmp_path):
    archive = build_archive(tmp_path)
    assert handlers.install(None, {"ref": str(archive)})[0] is True

    ok, data = handlers.doctor(None, {"rebuild": True})

    assert ok is True, data["problems"]
    assert (paths.packs_store_dir() / "index.json").is_file()


def test_scaffold_can_be_installed_and_executed(home, tmp_path):
    from crivonansky_pack_dev.handlers.plugin import run as scaffold
    from crivonansky.packs.dispatch import PackCommand

    ok, data = scaffold(None, {"name": "demo", "root": str(tmp_path / "src-packs")})
    assert ok is True and data["package"] == "crivonansky_pack_demo"

    ok, data = handlers.install(None, {"ref": data["path"]})
    assert ok is True

    entry = next(
        entry for entry in discover_packs() if entry.command == "demo"
    )
    ok, result = PackCommand(entry.manifest).execute(["run", "--exemplo", "x"])

    assert ok is True
    assert result == {"args": {"exemplo": "x"}}


def test_executor_exposes_pack_command():
    from crivonansky.factory import build_executor

    executor = build_executor()

    assert executor.registry.get("/pack") is not None
    output = executor.execute("/pack list")
    assert "Packs descobertos" in output


@pytest.mark.parametrize(
    "args, intent",
    [
        (["list"], "read"),
        (["doctor"], "read"),
        (["install"], "write"),
        (["remove"], "destructive"),
    ],
)
def test_mcp_classifies_pack(args, intent):
    assert classify("/pack", args, {}).intent == intent


def test_install_prepara_venv_do_pack(home, tmp_path, monkeypatch):
    from crivonansky.packs import runtime as pack_runtime

    archive = build_archive(tmp_path, runtime="venv")
    calls = {}

    def fake(command, requirements, **kwargs):
        calls.update(
            command=command, requirements=str(requirements), **kwargs
        )
        return paths.packs_store_dir() / command / "venv"

    monkeypatch.setattr(pack_runtime, "ensure_venv", fake)

    ok, data = handlers.install(None, {"ref": str(archive)})

    assert ok is True, data
    assert calls["command"] == "demo"
    assert calls["requirements"].endswith("requirements.txt")
    assert (paths.packs_store_dir() / "demo" / "requirements.txt").is_file()


def test_install_falha_e_remove_store_quando_venv_falha(home, tmp_path, monkeypatch):
    from crivonansky.bootstrap import BootstrapError
    from crivonansky.packs import runtime as pack_runtime

    archive = build_archive(tmp_path, runtime="venv")

    def boom(*args, **kwargs):
        raise BootstrapError("sem rede")

    monkeypatch.setattr(pack_runtime, "ensure_venv", boom)

    ok, data = handlers.install(None, {"ref": str(archive)})

    assert ok is False
    assert "sem rede" in data["error"]
    assert not (paths.packs_store_dir() / "demo").exists()
