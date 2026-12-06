"""A cópia do checkout deve espelhar a skill empacotada."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src" / "crivonansky" / "skills" / "crivonansky"
COPY = ROOT / ".opencode" / "skills" / "crivonansky"


def test_checkout_skill_matches_package():
    source_files = {
        path.relative_to(SOURCE): path.read_bytes()
        for path in SOURCE.rglob("*")
        if path.is_file()
    }
    copy_files = {
        path.relative_to(COPY): path.read_bytes()
        for path in COPY.rglob("*")
        if path.is_file()
    }
    assert source_files == copy_files
