# Gera o executável stub (Crivonansky.exe) com PyInstaller.
#
# O executável NÃO congela a TUI nem os packs: ele só localiza o Python e
# encaminha para `python -m crivonansky`; o bootstrap do runtime instala as
# dependências na primeira execução.
#
# Uso:
#   pip install pyinstaller
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_exe.ps1

param(
    [string]$Python = ".venv\Scripts\python.exe",
    [string]$Out = "dist"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$entry = Join-Path $root "src\crivonansky\_launcher.py"

if (-not (Test-Path $entry)) {
    Write-Error "entrypoint nao encontrado: $entry"
}

& $Python -c "import PyInstaller" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Error "PyInstaller nao instalado. Rode: pip install pyinstaller"
}

Push-Location $root
try {
    & $Python -m PyInstaller `
        --onefile `
        --console `
        --name Crivonansky `
        --distpath $Out `
        --workpath "build\pyinstaller" `
        --specpath "build\pyinstaller" `
        $entry

    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Host "OK: $(Join-Path $Out 'Crivonansky.exe')"
}
finally {
    Pop-Location
}
