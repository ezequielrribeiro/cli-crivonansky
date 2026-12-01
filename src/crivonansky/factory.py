from crivonansky.registry import CommandRegistry
from crivonansky.context import CLIContext
from crivonansky.loader import load_commands
from crivonansky.executor import CommandExecutor


def build_executor() -> CommandExecutor:
    registry = CommandRegistry()
    executor = CommandExecutor(registry)
    context = CLIContext(registry, executor)

    load_commands(registry, context)

    return executor