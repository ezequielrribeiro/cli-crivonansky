"""Testes das opções de task e do parser de ``/dev run``."""

from __future__ import annotations

import json

from crivonansky.factory import build_executor
from crivonansky.run.options import TaskOption, normalize_options


def _executor():
    return build_executor()


def _run(executor, line):
    output = executor.execute(line)
    ok, data = executor.last_result
    return ok, data, output


def _write_runfile(tmp_path, monkeypatch, source: str):
    (tmp_path / "runfile.py").write_text(source, encoding="utf-8")
    monkeypatch.chdir(tmp_path)


def test_task_options_are_passed_and_coerced(tmp_path, monkeypatch):
    _write_runfile(
        tmp_path,
        monkeypatch,
        "from crivonansky.run import task\n\n"
        "@task(options={'env': 'dev', 'force': False, 'count': 0})\n"
        "def deploy(env, force, count):\n"
        "    open('result.json', 'w').write(f'{env}|{force}|{count}')\n",
    )

    ok, data, _ = _run(
        _executor(),
        "/dev run --task deploy --env prod --option force=true --count 3",
    )

    assert ok is True, data
    assert (tmp_path / "result.json").read_text(encoding="utf-8") == "prod|True|3"


def test_task_options_can_use_option_flag(tmp_path, monkeypatch):
    _write_runfile(
        tmp_path,
        monkeypatch,
        "from crivonansky.run import task\n\n"
        "@task(options={'env': 'dev'})\n"
        "def deploy(env):\n"
        "    open('env.txt', 'w').write(env)\n",
    )

    ok, data, _ = _run(_executor(), "/dev run --task deploy --option env=prod")

    assert ok is True, data
    assert (tmp_path / "env.txt").read_text(encoding="utf-8") == "prod"


def test_required_task_option_is_validated(tmp_path, monkeypatch):
    _write_runfile(
        tmp_path,
        monkeypatch,
        "from crivonansky.run import task, TaskOption\n\n"
        "@task(options={'env': TaskOption('env', required=True)})\n"
        "def deploy(env):\n"
        "    pass\n",
    )

    ok, data, _ = _run(_executor(), "/dev run --task deploy")

    assert ok is False
    assert data["kind"] == "invalid_value"
    assert "obrigatório" in data["error"]


def test_invalid_task_option_value_is_reported(tmp_path, monkeypatch):
    _write_runfile(
        tmp_path,
        monkeypatch,
        "from crivonansky.run import task\n\n"
        "@task(options={'count': 0})\n"
        "def deploy(count):\n"
        "    pass\n",
    )

    ok, data, _ = _run(_executor(), "/dev run --task deploy --count abc")

    assert ok is False
    assert data["kind"] == "invalid_value"
    assert "inteiro" in data["error"]


def test_dry_run_does_not_execute(tmp_path, monkeypatch):
    _write_runfile(
        tmp_path,
        monkeypatch,
        "from crivonansky.run import task\n\n"
        "@task\n"
        "def touch():\n"
        "    open('touch.txt', 'w').write('x')\n",
    )

    ok, data, _ = _run(_executor(), "/dev run --task touch --dry-run")

    assert ok is True, data
    assert not (tmp_path / "touch.txt").exists()


def test_json_output(tmp_path, monkeypatch):
    _write_runfile(
        tmp_path,
        monkeypatch,
        "from crivonansky.run import task\n\n"
        "@task\n"
        "def ok():\n"
        "    return True\n",
    )

    ok, data, output = _run(_executor(), "/dev run --task ok --json")

    assert ok is True
    assert data["success"] is True
    payload = json.loads(output[output.index("{") :])
    assert payload["task"] == "ok"
    assert payload["events"]


def test_list_json(tmp_path, monkeypatch):
    _write_runfile(
        tmp_path,
        monkeypatch,
        "from crivonansky.run import task\n\n"
        "@task(deps=['clean'], options={'env': 'dev'})\n"
        "def build(env):\n"
        "    pass\n\n"
        "@task\n"
        "def clean():\n"
        "    pass\n",
    )

    ok, data, output = _run(_executor(), "/dev run list --json")

    assert ok is True
    payload = json.loads(output[output.index("{") :])
    names = {item["name"] for item in payload["tasks"]}
    assert {"build", "clean"} <= names
    build = next(item for item in payload["tasks"] if item["name"] == "build")
    assert build["deps"] == ["clean"]
    assert build["options"]["env"]["default"] == "dev"


def test_runfile_option_and_cwd(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    (project / "tasks.py").write_text(
        "from crivonansky.run import task\n\n"
        "@task\n"
        "def where():\n"
        "    import pathlib\n"
        "    pathlib.Path('where.txt').write_text(str(pathlib.Path.cwd()))\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    ok, data, _ = _run(
        _executor(),
        f"/dev run --task where --cwd \"{project}\" --runfile tasks.py",
    )

    assert ok is True, data
    assert (project / "where.txt").is_file()


def test_subprocess_isolation(tmp_path, monkeypatch):
    _write_runfile(
        tmp_path,
        monkeypatch,
        "from crivonansky.run import task\n\n"
        "@task\n"
        "def touch():\n"
        "    open('subprocess.txt', 'w').write('x')\n",
    )

    ok, data, _ = _run(_executor(), "/dev run --task touch --subprocess")

    assert ok is True, data
    assert data["subprocess"] is True
    assert (tmp_path / "subprocess.txt").is_file()


def test_nested_cmd_run_does_not_clear_registry(tmp_path, monkeypatch):
    _write_runfile(
        tmp_path,
        monkeypatch,
        "from crivonansky.run import task, cmd\n\n"
        "@task\n"
        "def inner():\n"
        "    open('inner.txt', 'w').write('x')\n\n"
        "@task\n"
        "def outer():\n"
        "    result = cmd('/dev run --task inner')\n"
        "    open('outer.txt', 'w').write(str(result['success']))\n",
    )

    ok, data, _ = _run(_executor(), "/dev run --task outer")

    assert ok is True, data
    assert (tmp_path / "inner.txt").is_file()
    assert (tmp_path / "outer.txt").read_text(encoding="utf-8") == "True"


def test_task_option_normalization():
    options = normalize_options(
        {
            "env": "dev",
            "force": False,
            "count": 2,
            "ratio": 1.5,
            "names": ["a", "b"],
            "required": TaskOption("required", required=True),
        }
    )

    assert options["env"].type == "str"
    assert options["force"].type == "bool"
    assert options["count"].type == "int"
    assert options["ratio"].type == "float"
    assert options["names"].type == "list"
    assert options["required"].required is True
