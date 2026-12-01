"""Superfície pública para packs. Estável dentro de ``API_VERSION``.

Só o que está aqui pode ser importado por um pack; o resto é interno.
"""

from crivonansky.command import Command, CommandResult
from crivonansky.packs.args import Action, ArgError, Args, Option
from crivonansky.packs.helpers.proc import ps_launch, run_capture
from crivonansky.packs.manifest import PackManifest, SubCommand
from crivonansky.packs.runtime import pack_python, pack_venv_dir
from crivonansky.paths import pack_state_dir, state_dir
from crivonansky.result_block import copy_to_clipboard, format_result, new_id
from crivonansky.security.redact import redact_secrets, redact_source, redact_text
from crivonansky.version import API_VERSION

__all__ = [
    "API_VERSION",
    "Action",
    "ArgError",
    "Args",
    "Command",
    "CommandResult",
    "Option",
    "PackManifest",
    "SubCommand",
    "copy_to_clipboard",
    "format_result",
    "new_id",
    "pack_python",
    "pack_state_dir",
    "pack_venv_dir",
    "ps_launch",
    "redact_secrets",
    "redact_source",
    "redact_text",
    "run_capture",
    "state_dir",
]
