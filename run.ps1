Set-ExecutionPolicy Bypass -Scope Process

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = Join-Path $root ".venv\Scripts\python.exe"

if (-not (Test-Path $py)) {
    Write-Error "Venv nao encontrado: $py. Rode o instalador primeiro."
    exit 1
}

$env:PYTHONPATH = (Join-Path $root "src")
$packs = Join-Path $root "packs"
if (Test-Path $packs) { $env:CRIVONANSKY_PACKS = $packs }
$config = Join-Path $root "crivonansky.json"
if (Test-Path $config) { $env:CRIVONANSKY_CONFIG = $config }

& $py -m crivonansky @args
exit $LASTEXITCODE
