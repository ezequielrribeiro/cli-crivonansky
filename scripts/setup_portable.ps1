# Cria o runtime portátil (.venv) e prepara o /mapper.
#
# Uso (na pasta da distribuição):
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
#
# O crivonansky.cmd e o Crivonansky.exe preferem .venv\Scripts\python.exe,
# então o mesmo runtime atende TUI, CLI, MCP e hooks.

[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$venv = Join-Path $root ".venv"
$venvPython = Join-Path $venv "Scripts\python.exe"
$requirements = Join-Path $root "requirements-portable.txt"
$cmd = Join-Path $root "crivonansky.cmd"

function Write-Step([string]$message) {
    Write-Host ""
    Write-Host "==> $message" -ForegroundColor Cyan
}

function Invoke-Checked {
    param([string[]]$Command, [string]$What)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $exit = 1
    try {
        & $Command[0] @($Command[1..($Command.Count - 1)]) 2>&1 | ForEach-Object { Write-Host "    $_" }
        $exit = $LASTEXITCODE
        if ($null -eq $exit) { $exit = 0 }
    }
    finally {
        $ErrorActionPreference = $previous
    }
    if ($exit -ne 0) {
        throw "$What falhou (exit $exit)"
    }
}

Write-Step "Verificando o Python"
$launcher = $null
$launcherArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
    $launcher = "py"
    $launcherArgs = @("-3")
}
elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $launcher = "python"
}
if (-not $launcher) {
    throw "Python 3.10+ nao encontrado. Instale em https://www.python.org/downloads/"
}

if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-Step "Criando .venv"
    Invoke-Checked (@($launcher) + $launcherArgs + @("-m", "venv", $venv)) "criar .venv"
}
else {
    Write-Host "    .venv ja existe: $venvPython"
}

if (-not (Test-Path -LiteralPath $requirements)) {
    throw "requirements-portable.txt nao encontrado em $root"
}

Write-Step "Instalando dependencias"
Invoke-Checked @($venvPython, "-m", "pip", "install", "--upgrade", "pip", "--disable-pip-version-check") "atualizar pip"
Invoke-Checked @($venvPython, "-m", "pip", "install", "--disable-pip-version-check", "-r", $requirements) "instalar requirements"

Write-Step "Validando o CLI"
Invoke-Checked @($cmd, "--version") "crivonansky --version"
Invoke-Checked @($cmd, "migrate", "--quiet") "crivonansky migrate"

Write-Step "Preparando o /mapper"
# Idempotente: preserva mapper.projects existentes e instala as deps do mapper
# no interpretador do CLI (.venv).
Invoke-Checked @($cmd, "mapper", "install", "--skip-docker") "mapper install"

Write-Step "Pronto"
Write-Host "    python:  $venvPython" -ForegroundColor Green
Write-Host "    MCP:     $venvPython `"$root\mcp_server.py`"" -ForegroundColor Green
Write-Host "    Configure o OpenCode para usar esse comando (veja docs/instalacao.md)." -ForegroundColor Green
