import subprocess
from pathlib import Path

from crivonansky.run import task, series

# O overlay local (runfile.local.py) é carregado pelo loader, não por este arquivo.


SCRIPT_DIR = Path(__file__).resolve().parent / "scripts" / "maintenance"
FIXTURE_DIR = (
    Path(__file__).resolve().parent
    / "packs"
    / "mapper"
    / "src"
    / "crivonansky_pack_mapper"
    / "fixture"
    / "exemplo-locadora"
)


def _run_elevated(script_name: str):
    script = SCRIPT_DIR / script_name
    inner = (
        f"Start-Process powershell -Verb RunAs "
        f"-ArgumentList '-ExecutionPolicy','Bypass','-File','{script}'"
    )
    subprocess.Popen(f'start powershell -NoExit -Command "{inner}"', shell=True)


@task
def fixture_setup():
    """Sobe a fixture MySQL/PHP do exemplo e cria os usuarios de leitura"""
    script = FIXTURE_DIR / "setup.ps1"
    if not script.is_file():
        raise FileNotFoundError(f"fixture nao encontrada: {script}")
    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
        ],
        cwd=FIXTURE_DIR,
        check=True,
    )


@task
def sync_clock():
    """Sincroniza o relogio do sistema (W32Time)"""
    _run_elevated("sync_clock.ps1")


@task
def update_apps():
    """Atualiza os aplicativos do computador via winget"""
    _run_elevated("update_apps.ps1")


@task
def clean_temp():
    """Remove arquivos temporarios e esvazia a lixeira"""
    _run_elevated("clean_temp.ps1")


@task
def cleanup_weekly():
    """Limpeza semanal de arquivos temporarios do sistema"""
    _run_elevated("clean_temp_weekly.ps1")


@task
def maintenance():
    """Manutencao do computador (relogio, aplicativos e limpeza)"""
    return series("sync_clock", "update_apps", "clean_temp")


@task
def default():
    """Task padrao (executada com /dev run)"""
    return maintenance()

