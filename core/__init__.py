"""Compatibilidade temporária (W1–W5): ``core.*`` -> ``crivonansky.*``.

Não é empacotado. Existe para ``runfile.local.py`` e scripts do usuário
continuarem funcionando durante a migração; será removido na W5.
"""

import importlib
import importlib.abc
import importlib.machinery
import importlib.util
import sys
import warnings

_TARGET = "crivonansky"
_warned = False


class _AliasLoader(importlib.abc.Loader):
    def __init__(self, target: str):
        self._target = target

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        global _warned
        if not _warned:
            _warned = True
            warnings.warn(
                "importar 'core' está obsoleto; use 'crivonansky'",
                DeprecationWarning,
                stacklevel=3,
            )
        # Substitui o módulo vazio pelo real ANTES do import system recolher
        # sys.modules[spec.name] — as duas chaves apontam para o mesmo objeto.
        sys.modules[module.__spec__.name] = importlib.import_module(self._target)


class _AliasFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname != "core" and not fullname.startswith("core."):
            return None
        real = _TARGET + fullname[len("core"):]
        try:
            real_spec = importlib.util.find_spec(real)
        except (ImportError, AttributeError, ValueError):
            return None
        if real_spec is None:
            return None
        return importlib.machinery.ModuleSpec(
            fullname, _AliasLoader(real), origin=real_spec.origin
        )


if not any(isinstance(f, _AliasFinder) for f in sys.meta_path):
    sys.meta_path.insert(0, _AliasFinder())
