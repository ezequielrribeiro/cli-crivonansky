import sys


def _ensure_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass


def _run_non_interactive(argv: list[str]) -> int:
    """Executa um comando a partir dos argumentos e devolve o exit code.

    Aceita o comando com ou sem o prefixo "/". O texto de saída é impresso
    sem marcação Rich (REQ-N06) e o exit code reflete o resultado do comando.
    """
    from crivonansky.factory import build_executor
    from crivonansky.output import strip_markup

    executor = build_executor()
    output = executor.execute_args(argv)

    if output:
        print(strip_markup(output))

    success, _ = executor.last_result
    return 0 if success else 1


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    _ensure_utf8()

    if argv[:1] in (["--version"], ["-V"]):
        from crivonansky.version import __version__

        print(f"crivonansky {__version__}")
        raise SystemExit(0)

    from crivonansky.bootstrap import BootstrapError, ensure_runtime

    try:
        ensure_runtime(argv)
    except BootstrapError as exc:
        print(f"[crivo] {exc}", file=sys.stderr)
        raise SystemExit(1) from None

    from crivonansky import paths

    if not paths.config_file().is_file() and argv[:1] not in (
        ["setup"],
        ["skill"],
        ["update"],
        ["mcp"],
    ):
        from crivonansky import migrate

        migrate.run(["--quiet"])

    if argv[:1] == ["migrate"]:
        from crivonansky import migrate

        raise SystemExit(migrate.run(argv[1:]))

    if argv[:1] == ["doctor"]:
        from crivonansky import doctor

        raise SystemExit(doctor.run(argv[1:]))

    if argv[:1] == ["setup"]:
        from crivonansky.integration.setup_cmd import setup

        raise SystemExit(setup(argv[1:]))

    if argv[:1] == ["skill"]:
        from crivonansky.integration.setup_cmd import skill

        raise SystemExit(skill(argv[1:]))

    if argv[:1] == ["mcp"]:
        from crivonansky.integration.setup_cmd import mcp

        raise SystemExit(mcp(argv[1:]))

    if argv[:1] == ["update"]:
        from crivonansky import update as update_cmd

        raise SystemExit(update_cmd.run(argv[1:]))

    if argv:
        raise SystemExit(_run_non_interactive(argv))

    from crivonansky.cli.app import MyCLIApp
    from crivonansky.factory import build_executor

    app = MyCLIApp(build_executor())
    app.run()


if __name__ == "__main__":
    main()
