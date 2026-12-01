"""Comandos embutidos no SDK: sempre disponíveis, sem instalação."""

from crivonansky.commands.help import HelpCommand
from crivonansky.commands.pack import PACK as PACK_COMMAND

BUILTIN_COMMANDS = (HelpCommand,)
BUILTIN_PACKS = (("pack", PACK_COMMAND),)

__all__ = ["BUILTIN_COMMANDS", "BUILTIN_PACKS"]
