"""Pack ``/dev``: tasks do runfile, git e scaffold de packs."""

from crivonansky.packs.args import Action, Option
from crivonansky.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="dev",
    DESCRIPTION="Tasks do runfile, comandos git e scaffolds",
    SUBS={
        "run": SubCommand(
            "",
            "crivonansky_pack_dev.handlers.run:run",
            "Executa tasks do runfile.py",
            default_action="run",
            actions=(
                Action(
                    "run",
                    "Executa uma task",
                    options=(
                        Option("task", default="default", metavar="nome"),
                        Option("watch", type="bool", help="Executa em modo watch"),
                        Option(
                            "watch-background",
                            type="bool",
                            help="Inicia o watch em background e retorna",
                        ),
                    ),
                ),
                Action("list", "Lista as tasks registradas"),
                Action("init", "Cria um runfile.py de exemplo"),
            ),
        ),
        "git": SubCommand(
            "",
            "crivonansky_pack_dev.handlers.git:run",
            "Executa um comando git (precisa começar com 'git')",
            options=(
                Option("root-dir", required=True, metavar="dir"),
                Option("command", required=True, metavar="cmd"),
            ),
        ),
        "plugin": SubCommand(
            "",
            "crivonansky_pack_dev.handlers.plugin:run",
            "Gera um pacote de plugin instalável (pyproject + entry point)",
            options=(
                Option("name", required=True, metavar="nome"),
                Option("root", default="packs", metavar="dir", help="diretório destino"),
                Option("venv", type="bool", help="cria requirements.txt e runtime=venv"),
            ),
        ),
        "pack": SubCommand(
            "",
            "crivonansky_pack_dev.handlers.pack:run",
            "Gera o .crivopack de um pack (instalação offline)",
            options=(
                Option("name", required=True, metavar="nome", help="pasta do pack ou nome em packs/"),
                Option("out", metavar="arquivo", help="destino (default: <pack>/dist/<cmd>-<versão>.crivopack)"),
                Option("force", type="bool", help="sobrescreve o destino"),
            ),
        ),
        "venv": SubCommand(
            "",
            "crivonansky_pack_dev.handlers.venv:run",
            "Cria/atualiza o venv próprio do pack (runtime=venv)",
            options=(
                Option("name", required=True, metavar="nome", help="pasta do pack ou nome em packs/"),
                Option("force", type="bool", help="recria o venv"),
                Option("offline", type="bool", help="instala com --no-index (CRIVONANSKY_WHEELHOUSE)"),
            ),
        ),
    },
)
