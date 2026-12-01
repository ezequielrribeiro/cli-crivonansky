import typing
from pathlib import Path

from crivonansky.run.task_registry import TaskRegistry
from crivonansky.run.task import TaskDefinition
from crivonansky.run.series_parallel import series, parallel, Composite
from crivonansky.run.src import src
from crivonansky.run.dest import dest
from crivonansky.run.pipeline import PipeStream
from crivonansky.run.transforms import rename, replace, filter, through

_registry = TaskRegistry()
_executor = None


def task(name=None, deps=None):
    if callable(name):
        fn = name
        task_name = fn.__name__
        desc = (fn.__doc__ or "").strip()
        _registry.register(task_name, TaskDefinition(task_name, fn=fn, deps=[], description=desc))
        fn._is_task = True
        fn._task_name = task_name
        return fn

    def decorator(fn):
        task_name = name or fn.__name__
        desc = (fn.__doc__ or "").strip()
        _registry.register(task_name, TaskDefinition(task_name, fn=fn, deps=deps or [], description=desc))
        fn._is_task = True
        fn._task_name = task_name
        return fn
    return decorator


def cmd(command_line: str):
    """Executa um comando da CLI e devolve seus dados de retorno.

    O output continua sendo impresso (visivel na TUI do Crivonansky) e tambem
    e devolvido para uso em fluxos, no formato {"success": bool, **dados}.
    Retorna None apenas quando nao ha executor disponivel.
    """
    if _executor is None:
        print("[red]Executor nao disponivel (cmd() usado fora de runfile?)[/red]")
        return None
    result = _executor.execute(command_line)
    if result:
        print(result)

    success, data = _executor.last_result
    return {"success": success, **(data or {})}


def watch(patterns: typing.Union[str, list[str]], *task_refs: typing.Any, debounce: int = 200):
    from crivonansky.run.watcher import Watcher
    watcher = Watcher(patterns, task_refs, debounce=debounce)
    watcher.start()


def set_executor(executor):
    global _executor
    _executor = executor


def get_registry() -> TaskRegistry:
    return _registry


def clear_registry():
    _registry.clear()
