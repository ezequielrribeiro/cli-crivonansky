import sys

from crivonansky.bootstrap import build_executor
from crivonansky.output import strip_markup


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
    if not argv:
        return 1

    executor = build_executor()
    output = executor.execute_args(argv)

    if output:
        print(strip_markup(output))

    success, _ = executor.last_result
    return 0 if success else 1


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    _ensure_utf8()

    if argv[:1] == ["migrate"]:
        from crivonansky import migrate

        raise SystemExit(migrate.run(argv[1:]))

    if argv:
        raise SystemExit(_run_non_interactive(argv))

    from crivonansky.cli.app import MyCLIApp

    app = MyCLIApp(build_executor())
    app.run()


if __name__ == "__main__":
    main()
