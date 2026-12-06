# Crivonansky installer/updater for Windows (PowerShell 5.1+).
#
# Fresh install:
#   irm https://github.com/ezequielrribeiro/cli-crivonansky/releases/latest/download/install.ps1 | iex
#
# Local bundle:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
#
# Update:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Update

[CmdletBinding()]
param(
    [switch]$Update,
    [switch]$Rollback,
    [string]$Version = "",
    [string]$From = "",
    [string]$Agents = "auto",
    # MCP é opcional. O padrão integra apenas a skill + CLI.
    [string]$Mcp = "off",
    [switch]$NoSkill,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$Repo = "ezequielrribeiro/cli-crivonansky"
$LatestManifest = "https://github.com/$Repo/releases/latest/download/release.json"
$StateDir = if ($env:CRIVONANSKY_HOME) { $env:CRIVONANSKY_HOME } else { Join-Path $env:LOCALAPPDATA "crivonansky" }
$UpdatesDir = Join-Path $StateDir "updates"
$PreviousDir = Join-Path $UpdatesDir "previous"
$PythonPin = "3.12"

function Write-Step([string]$Message) {
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Invoke-Checked {
    param([string[]]$Command, [string]$What)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $Command[0] @($Command[1..($Command.Count - 1)]) 2>&1 | ForEach-Object { Write-Host "    $_" }
        $exit = $LASTEXITCODE
        if ($null -eq $exit) { $exit = 0 }
    }
    finally {
        $ErrorActionPreference = $previous
    }
    if ($exit -ne 0) {
        throw "$What failed (exit $exit)"
    }
}

function Refresh-Path {
    $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machine;$user"
}

function Add-ToUserPath([string]$Directory) {
    if (-not $Directory) { return }
    $current = [Environment]::GetEnvironmentVariable("Path", "User")
    $parts = @($current -split ";" | Where-Object { $_ })
    if ($parts -notcontains $Directory) {
        $next = (@($parts) + $Directory) -join ";"
        [Environment]::SetEnvironmentVariable("Path", $next, "User")
    }
    if (($env:Path -split ";") -notcontains $Directory) {
        $env:Path = "$Directory;$env:Path"
    }
}

function Ensure-Uv {
    $existing = Get-Command uv -ErrorAction SilentlyContinue
    if ($existing -and $existing.Source -notmatch '\\\.venv\\') {
        Write-Host "    uv: $($existing.Source)"
        return
    }
    if ($existing) {
        Write-Warning "uv encontrado apenas no checkout ($($existing.Source)); instalando uma copia persistente"
    }
    Write-Step "Installing uv"
    $installed = $false
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        try {
            Invoke-Checked @("winget", "install", "--id", "astral-sh.uv", "-e", "--silent", "--accept-package-agreements", "--accept-source-agreements") "winget install uv"
            $installed = $true
        }
        catch {
            Write-Warning "winget failed: $($_.Exception.Message)"
        }
    }
    if (-not $installed) {
        Invoke-Checked @("powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "irm https://astral.sh/uv/install.ps1 | iex") "uv installer"
    }
    Refresh-Path
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        throw "uv was installed but is not on PATH. Open a new terminal and run this installer again."
    }
}

function Ensure-Python {
    Write-Step "Provisioning Python $PythonPin"
    Invoke-Checked @("uv", "python", "install", $PythonPin) "uv python install"
}

function Read-Manifest([string]$PathOrUrl) {
    if ($PathOrUrl -match "^https?://") {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        return Invoke-RestMethod -Uri $PathOrUrl -UseBasicParsing
    }
    $path = $PathOrUrl
    if (Test-Path -LiteralPath $path -PathType Container) {
        $path = Join-Path $path "release.json"
    }
    return Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json
}

function Get-ManifestBase([string]$PathOrUrl) {
    if ($PathOrUrl -match "^https?://") {
        return $PathOrUrl.Substring(0, $PathOrUrl.LastIndexOf("/"))
    }
    if (Test-Path -LiteralPath $PathOrUrl -PathType Container) { return (Resolve-Path $PathOrUrl).Path }
    return (Split-Path -Parent (Resolve-Path $PathOrUrl).Path)
}

function Resolve-ManifestSource {
    if ($From) { return $From }
    return $LatestManifest
}

function Get-Artifact {
    param([string]$Name, [string]$Base, [string]$Dest)
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Dest) | Out-Null
    if ($Base -match "^https?://") {
        $url = "$Base/$Name"
        Invoke-WebRequest -Uri $url -OutFile $Dest -UseBasicParsing
    }
    else {
        $source = Join-Path $Base $Name
        if (-not (Test-Path -LiteralPath $source)) { throw "artifact not found: $source" }
        $sourceFull = [IO.Path]::GetFullPath($source)
        $destFull = [IO.Path]::GetFullPath($Dest)
        if ($sourceFull -ne $destFull) {
            Copy-Item -LiteralPath $source -Destination $Dest -Force
        }
    }
    return $Dest
}

function Assert-Hash([string]$Path, [string]$Expected) {
    if (-not $Expected) { return }
    $actual = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLower()
    if ($actual -ne $Expected.ToLower()) {
        throw "SHA256 mismatch for $Path`: $actual"
    }
}

function Get-ToolBin {
    try {
        $bin = (& uv tool dir --bin 2>$null | Select-Object -First 1)
        if ($bin) { return $bin.Trim() }
    }
    catch { }
    return (Join-Path $env:USERPROFILE ".local\bin")
}

function Get-ToolPython {
    $toolDir = (& uv tool dir 2>$null | Select-Object -First 1)
    if (-not $toolDir) { return $null }
    $candidate = Join-Path $toolDir.Trim() "crivonansky\Scripts\python.exe"
    if (Test-Path -LiteralPath $candidate) { return $candidate }
    return $null
}

function Get-MapperRequirements {
    param($Manifest, [string]$Base, [string]$WorkDir)
    $mapper = $Manifest.packs.mapper
    if (-not $mapper) { return $null }
    $packPath = Get-Artifact -Name $mapper.file -Base $Base -Dest (Join-Path $WorkDir $mapper.file)
    Assert-Hash $packPath $mapper.sha256
    $extract = Join-Path $WorkDir "mapper-extract"
    Remove-Item -LiteralPath $extract -Recurse -Force -ErrorAction SilentlyContinue
    $zipCopy = Join-Path $WorkDir "mapper-package.zip"
    Copy-Item -LiteralPath $packPath -Destination $zipCopy -Force
    Expand-Archive -LiteralPath $zipCopy -DestinationPath $extract -Force
    $requirements = Join-Path $extract "requirements.txt"
    if (Test-Path -LiteralPath $requirements) { return $requirements }
    return $null
}

function Save-Previous {
    param($Manifest, [string]$Base, [string]$VersionName)
    if (Test-Path -LiteralPath $PreviousDir) {
        Remove-Item -LiteralPath $PreviousDir -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $PreviousDir | Out-Null
    try {
        $tag = "v$VersionName"
        $url = "https://github.com/$Repo/releases/download/$tag/crivonansky-$VersionName-py3-none-any.whl"
        $wheel = Join-Path $PreviousDir "crivonansky-$VersionName-py3-none-any.whl"
        Invoke-WebRequest -Uri $url -OutFile $wheel -UseBasicParsing
        Copy-Item -LiteralPath (Join-Path $Base "release.json") -Destination (Join-Path $PreviousDir "release.json") -ErrorAction SilentlyContinue
        Write-Host "    previous version saved in $PreviousDir"
    }
    catch {
        Write-Warning "could not save the previous wheel for rollback: $($_.Exception.Message)"
    }
}

function Install-Core {
    param($Manifest, [string]$Base, [string]$WorkDir)
    Write-Step "Installing Crivonansky $($Manifest.version)"
    $core = $Manifest.core
    $wheel = Get-Artifact -Name $core.wheel -Base $Base -Dest (Join-Path $WorkDir $core.wheel)
    Assert-Hash $wheel $core.sha256
    $requirements = Get-MapperRequirements -Manifest $Manifest -Base $Base -WorkDir $WorkDir
    $args = @("tool", "install", "--python", $PythonPin, "--force")
    if ($requirements) { $args += @("--with-requirements", $requirements) }
    $args += $wheel
    Invoke-Checked (@("uv") + $args) "uv tool install"
    $bin = Get-ToolBin
    Add-ToUserPath $bin
    if (-not (Get-Command crivonansky -ErrorAction SilentlyContinue)) {
        $env:Path = "$bin;$env:Path"
    }
}

function Install-Packs {
    param($Manifest, [string]$Base, [string]$WorkDir)
    Write-Step "Installing packs"
    foreach ($name in $Manifest.packs.PSObject.Properties.Name) {
        $pack = $Manifest.packs.$name
        $file = Get-Artifact -Name $pack.file -Base $Base -Dest (Join-Path $WorkDir $pack.file)
        Assert-Hash $file $pack.sha256
        Invoke-Checked @("crivonansky", "/pack", "install", "--ref", $file, "--force") "install pack $name"
    }
}

function Prepare-Config {
    Write-Step "Preparing config"
    Invoke-Checked @("crivonansky", "migrate", "--quiet") "crivonansky migrate"
}

function Integrate {
    Write-Step "Integrating agents"
    $args = @("setup", "--agents", $Agents, "--mcp", $Mcp, "--force")
    if ($NoSkill) { $args += "--no-skill" }
    Invoke-Checked (@("crivonansky") + $args) "crivonansky setup"
    Invoke-Checked @("crivonansky", "doctor") "crivonansky doctor"
}

function Install-FromManifest {
    param($Manifest, [string]$Base, [string]$WorkDir)
    if ($DryRun) {
        Write-Host "dry-run: would install $($Manifest.version) from $Base"
        return
    }
    $current = ""
    try { $current = ((& crivonansky --version) -replace "^crivonansky\s+", "").Trim() } catch { }
    if ($Update -and $current -and $current -ne $Manifest.version) {
        Save-Previous -Manifest $Manifest -Base $Base -VersionName $current
    }
    Install-Core -Manifest $Manifest -Base $Base -WorkDir $WorkDir
    Prepare-Config
    Install-Packs -Manifest $Manifest -Base $Base -WorkDir $WorkDir
    Integrate
}

function Invoke-Rollback {
    Write-Step "Rolling back"
    $manifestPath = Join-Path $PreviousDir "release.json"
    if (-not (Test-Path -LiteralPath $manifestPath)) {
        throw "no previous version saved in $PreviousDir"
    }
    $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $wheel = Get-ChildItem -LiteralPath $PreviousDir -Filter "*.whl" | Select-Object -First 1
    if (-not $wheel) { throw "previous wheel not found" }
    if ($DryRun) {
        Write-Host "dry-run: would rollback to $($manifest.version)"
        return
    }
    Invoke-Checked @("uv", "tool", "install", "--python", $PythonPin, "--force", $wheel.FullName) "uv tool install (rollback)"
    Prepare-Config
    Integrate
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
Write-Step "Crivonansky installer"
Write-Host "    state: $StateDir"

if ($Rollback) {
    Ensure-Uv
    Invoke-Rollback
    Write-Step "Rollback complete"
    exit 0
}

Ensure-Uv
Ensure-Python

$source = Resolve-ManifestSource
$manifest = Read-Manifest $source
$base = Get-ManifestBase $source
if ($Version -and $Version -ne $manifest.version) {
    throw "manifest version $($manifest.version) does not match -Version $Version"
}

$work = Join-Path $UpdatesDir $manifest.version
New-Item -ItemType Directory -Force -Path $work | Out-Null

Install-FromManifest -Manifest $manifest -Base $base -WorkDir $work

Write-Step "Done"
$bin = Get-ToolBin
Write-Host "    crivonansky: $(Join-Path $bin 'crivonansky.exe')"
Write-Host "    Open a new terminal if the command is not found."
Write-Host "    Update later with: crivonansky update"
