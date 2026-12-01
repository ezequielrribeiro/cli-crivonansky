"""Descoberta de comandos soltos (``commands/*.py``) e dos packs.

Os packs são descobertos por :func:`crivonansky.packs.registry.load_packs`
(enquanto a W2 não troca por entry points).
"""

import importlib
import importlib.util
import inspect
import os

from crivonansky.command import Command
from crivonansky.packs.registry import load_packs


def _package_path(package: str) -> str:
    try:
        spec = importlib.util.find_spec(package)
    except ModuleNotFoundError as exc:  # pragma: no cover - erro de instalação
        raise ImportError(f"pacote de comandos não encontrado: {package}") from exc

    if spec is None or not spec.submodule_search_locations:
        raise ImportError(f"pacote de comandos não encontrado: {package}")

    return list(spec.submodule_search_locations)[0]


def load_commands(registry, context, package="commands"):
    package_path = _package_path(package)

    for file in os.listdir(package_path):
        if file.endswith(".py") and not file.startswith("__"):
            module_name = f"{package}.{file[:-3]}"
            module = importlib.import_module(module_name)

            for _, obj in inspect.getmembers(module):
                if (
                    inspect.isclass(obj)
                    and issubclass(obj, Command)
                    and obj is not Command
                ):
                    instance = obj()
                    instance.context = context

                    name = instance.name
                    if not name.startswith("/"):
                        name = f"/{name}"
                    registry.register(name, instance)

    # Packs: um comando por domínio, descobertos em commands/packs/.
    load_packs(registry, context)
