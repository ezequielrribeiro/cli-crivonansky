"""Comandos embutidos no SDK: sempre disponíveis, sem instalação."""

from crivonansky.commands.pack import PACK as PACK_COMMAND

BUILTIN_PACKS = (("pack", PACK_COMMAND),)

__all__ = ["BUILTIN_PACKS"]
