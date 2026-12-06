"""Instalação da skill do Crivonansky nos quatro agentes suportados."""

from __future__ import annotations

import json
import os
import shutil
import time
from pathlib import Path

from crivonansky import paths, version
from crivonansky.integration.agents import Agent, get_agent

STATE_FILE = "agents.json"


def skill_source() -> Path:
    """Diretório canônico da skill dentro do pacote instalado."""
    source = Path(__file__).resolve().parents[1] / "skills" / "crivonansky"
    if not (source / "SKILL.md").is_file():
        raise FileNotFoundError(f"skill não encontrada no pacote: {source}")
    return source


def _state_file() -> Path:
    return paths.state_dir() / STATE_FILE


def _read_state() -> dict:
    try:
        data = json.loads(_state_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_state(data: dict) -> None:
    paths.ensure_state_dir()
    _state_file().write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _record_key(agent_id: str, scope: str) -> str:
    return f"{agent_id}:{scope}"


def _link_tree(source: Path, target: Path) -> bool:
    try:
        if target.exists() or target.is_symlink():
            target.unlink() if target.is_symlink() else shutil.rmtree(target)
        os.symlink(source, target, target_is_directory=True)
        return True
    except (OSError, NotImplementedError):
        return False


def _copy_tree(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{target.name}.tmp-{os.getpid()}")
    backup = target.with_name(f".{target.name}.old-{os.getpid()}")
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(backup, ignore_errors=True)
    try:
        shutil.copytree(source, tmp)
        if target.exists():
            try:
                target.rename(backup)
            except OSError:
                shutil.rmtree(target)
        tmp.replace(target)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(backup, ignore_errors=True)


def install_skill(
    agent: Agent | str,
    *,
    scope: str = "user",
    root: str | Path | None = None,
    path: str | Path | None = None,
    link: bool = False,
    force: bool = False,
    dry_run: bool = False,
) -> dict:
    """Copia (ou linka) a skill para o diretório do agente."""
    target_agent = get_agent(agent) if isinstance(agent, str) else agent
    if scope not in ("user", "project"):
        raise ValueError("scope deve ser 'user' ou 'project'")
    source = skill_source()
    if path:
        dest = Path(path).expanduser().resolve() / "crivonansky"
    else:
        dest = target_agent.skill_path(scope, root)
    state = _read_state()
    key = _record_key(target_agent.id, scope)
    previous = state.get(key) if isinstance(state.get(key), dict) else {}
    same = (
        dest.is_dir()
        and previous.get("version") == version.__version__
        and previous.get("path") == str(dest)
    )
    action = "update" if dest.exists() else "install"
    if same and not force:
        return {
            "id": target_agent.id,
            "scope": scope,
            "path": str(dest),
            "action": "skip",
        }
    if dry_run:
        return {
            "id": target_agent.id,
            "scope": scope,
            "path": str(dest),
            "action": action,
            "dry_run": True,
        }

    if link and _link_tree(source, dest):
        action = "link"
    else:
        _copy_tree(source, dest)
    state[key] = {
        "id": target_agent.id,
        "name": target_agent.name,
        "scope": scope,
        "path": str(dest),
        "version": version.__version__,
        "installed_at": int(time.time()),
        "link": action == "link",
    }
    _write_state(state)
    return {
        "id": target_agent.id,
        "scope": scope,
        "path": str(dest),
        "action": action,
    }


def remove_skill(
    agent: Agent | str,
    *,
    scope: str = "user",
    root: str | Path | None = None,
    path: str | Path | None = None,
    dry_run: bool = False,
) -> dict:
    target_agent = get_agent(agent) if isinstance(agent, str) else agent
    dest = (
        Path(path).expanduser().resolve() / "crivonansky"
        if path
        else target_agent.skill_path(scope, root)
    )
    state = _read_state()
    key = _record_key(target_agent.id, scope)
    if dry_run:
        return {"id": target_agent.id, "scope": scope, "path": str(dest), "dry_run": True}
    if dest.exists():
        if dest.is_symlink():
            dest.unlink()
        else:
            shutil.rmtree(dest)
    state.pop(key, None)
    _write_state(state)
    return {"id": target_agent.id, "scope": scope, "path": str(dest), "removed": True}


def list_skills() -> list[dict]:
    state = _read_state()
    result = []
    for key, value in sorted(state.items()):
        if not isinstance(value, dict):
            continue
        path = Path(str(value.get("path") or ""))
        result.append({**value, "key": key, "exists": path.is_dir()})
    return result


def installed_agents() -> list[dict]:
    return [item for item in list_skills() if item.get("exists")]


__all__ = [
    "STATE_FILE",
    "install_skill",
    "installed_agents",
    "list_skills",
    "remove_skill",
    "skill_source",
]
