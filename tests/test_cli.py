"""Entrypoint: ``--version`` sem depender do bootstrap/TUI."""

import pytest

from crivonansky.cli import run as cli
from crivonansky.version import __version__


@pytest.mark.parametrize("flag", ["--version", "-V"])
def test_version_flag(flag, capsys):
    with pytest.raises(SystemExit) as excinfo:
        cli.main([flag])

    assert excinfo.value.code == 0
    assert f"crivonansky {__version__}" in capsys.readouterr().out
