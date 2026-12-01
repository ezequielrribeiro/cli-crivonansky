"""Compatibilidade: a descoberta de packs vive em :mod:`crivonansky.plugins`.

Este módulo mantém a assinatura antiga ``(pasta, manifesto)`` usada por scripts
e testes; o loader e o catálogo do MCP usam :func:`crivonansky.plugins.load_packs`.
"""

from __future__ import annotations

import importlib.util
import os

from crivonansky.packs.dispatch import PackCommand
from crivonansky.packs.manifest import PackManifest
from crivonansky.plugins import discover_packs


def package_root(package: str = "commands.packs") -> str | None:
    """Diretório da package dos packs (``None`` quando ela não existe)."""
    try:
        spec = importlib.util.find_spec(package)
    except ModuleNotFoundError:
        return None
    if spec is None or not spec.submodule_search_locations:
        return None
    return list(spec.submodule_search_locations)[0]


def discover(package: str = "commands.packs") -> list[tuple[str, PackManifest]]:
    """Lista ``(pasta, manifesto)`` do layout legado, em ordem estável."""
    entries = discover_packs(
        package,
        include_builtins=False,
        include_entrypoints=False,
        include_store=False,
    )
    return [
        (entry.id, entry.manifest)
        for entry in entries
        if entry.origin == "legacy"
    ]


def check_duplicates(found: list[tuple[str, PackManifest]]) -> None:
    """Falha se dois packs registrarem o mesmo comando."""
    seen: dict[str, str] = {}
    for folder, manifest in found:
        name = manifest.COMMAND
        if name in seen:
            raise ValueError(
                f"comando duplicado: /{name} ({seen[name]} e {folder})"
            )
        seen[name] = folder


def load_packs(registry, context=None, package: str = "commands.packs") -> list[str]:
    """Registra um ``Command`` por pack do layout legado."""
    found = discover(package)
    check_duplicates(found)

    registered: list[str] = []
    for _folder, manifest in found:
        command = PackCommand(manifest)
        command.context = context
        registry.register(f"/{manifest.COMMAND}", command)
        registered.append(manifest.COMMAND)
    return registered


__all__ = ["check_duplicates", "discover", "load_packs", "package_root"]
