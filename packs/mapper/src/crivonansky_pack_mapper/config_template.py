"""Geração da seção ``mapper`` no ``crivonansky.local.json``.

O ``mapper.example.json`` é a fonte única do template (com o marcador
``{{PLUGIN_ROOT}}``); o instalador substitui o marcador e grava a seção
``mapper`` no overlay local da config única.
"""

import json
import os
from pathlib import Path

from crivonansky import paths

PLUGIN_ROOT = Path(__file__).resolve().parent
TEMPLATE_NAME = "mapper.example.json"
TOKEN = "{{PLUGIN_ROOT}}"
WORKSPACE_TOKEN = "{{WORKSPACE}}"
VENV_TOKEN = "{{VENV}}"
STATE_WORKSPACE = paths.pack_state_dir("mapper")
STATE_VENV = paths.packs_store_dir() / "mapper" / ".venv"


def workspace_dir(plugin_root=None, create: bool = True) -> Path:
    if plugin_root:
        workspace = Path(plugin_root) / "workspace"
    else:
        workspace = STATE_WORKSPACE
    if create:
        workspace.mkdir(parents=True, exist_ok=True)
    return workspace


def config_path(plugin_root=None) -> Path:
    """Caminho do ``mapper.yaml`` legado (leitura/migração)."""
    return workspace_dir(plugin_root, create=False) / "mapper.yaml"


def render(plugin_root=None) -> str:
    """Template JSON com os marcadores substituídos (compatibilidade/documentação)."""
    root = Path(plugin_root or PLUGIN_ROOT).resolve()
    workspace = workspace_dir(plugin_root, create=False)
    template = (root / TEMPLATE_NAME).read_text(encoding="utf-8")
    return (
        template.replace(TOKEN, root.as_posix())
        .replace(WORKSPACE_TOKEN, workspace.as_posix())
        .replace(VENV_TOKEN, STATE_VENV.as_posix())
    )


def render_dict(plugin_root=None) -> dict:
    """Template convertido em objeto, com caminhos absolutos do plugin."""
    root = Path(plugin_root or PLUGIN_ROOT).resolve()
    data = json.loads(render(root))
    if not isinstance(data, dict):
        raise ValueError(
            f"{TEMPLATE_NAME} deve render um objeto (recebido {type(data).__name__})"
        )
    return data


def write_default_config(
    plugin_root=None,
    force: bool = False,
    target_config=None,
) -> Path:
    """Grava a seção ``mapper`` no overlay local e devolve a config base.

    ``target_config`` permite apontar para outro ``crivonansky.json`` (usado
    nos testes). Sem ``force``, uma seção já preenchida é preservada.
    """
    root = Path(plugin_root or PLUGIN_ROOT).resolve()
    data = render_dict(root)

    from crivonansky.packs.config import config_path as root_config_path, set_section

    base = Path(target_config) if target_config else Path(root_config_path())
    set_section("mapper", data, path=str(base), force=force)
    return base


def resolve(plugin_root=None, path: str | None = None) -> str:
    """Resolve um caminho relativo ao plugin (útil para paths do template)."""
    root = Path(plugin_root or PLUGIN_ROOT).resolve()
    if not path:
        return str(root)
    candidate = Path(path)
    if candidate.is_absolute():
        return str(candidate)
    return os.path.abspath(root / candidate)
