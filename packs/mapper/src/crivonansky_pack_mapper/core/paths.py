"""Caminhos compartilhados do mapper (workspace, venv e home)."""

import os
from pathlib import Path

from crivonansky import paths

MAPPER_HOME = Path(
    os.environ.get("MAPPER_HOME") or paths.packs_store_dir() / "mapper"
)
WORKSPACE = Path(
    os.environ.get("MAPPER_WORKSPACE")
    or os.environ.get("HARNESS_WORKSPACE")
    or paths.pack_state_dir("mapper")
)
VENV = MAPPER_HOME / ".venv"
