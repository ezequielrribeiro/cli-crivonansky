#Requires -Version 5.1
<#
Descobre a instalação viva do Crivonansky sem caminhos fixos.

Uso:
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/discover.ps1
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/discover.ps1 -Root <dir> -Python <exe>

Saída: JSON com root, python, mcp_server, cli, state_dir, config, overlay,
status do processo MCP e allow_write (quando legível).
#>
[CmdletBinding()]
param(
    [string]$Root,
    [string]$Python
)

$ErrorActionPreference = 'SilentlyContinue'

function Get-FullPath([string]$Path) {
    if (-not $Path) { return $null }
    try { return [System.IO.Path]::GetFullPath($Path) } catch { return $null }
}

function Get-ExistingFile([string]$Path) {
    if ($Path -and (Test-Path -LiteralPath $Path -PathType Leaf)) {
        try { return (Resolve-Path -LiteralPath $Path).Path } catch { return $Path }
    }
    return $null
}

function Get-OpenCodeConfigs {
    $list = New-Object System.Collections.Generic.List[string]
    if ($env:XDG_CONFIG_HOME) {
        $list.Add((Join-Path $env:XDG_CONFIG_HOME 'opencode/opencode.jsonc'))
        $list.Add((Join-Path $env:XDG_CONFIG_HOME 'opencode/opencode.json'))
    }
    if ($env:USERPROFILE) {
        $list.Add((Join-Path $env:USERPROFILE '.config/opencode/opencode.jsonc'))
        $list.Add((Join-Path $env:USERPROFILE '.config/opencode/opencode.json'))
    }
    if ($env:APPDATA) {
        $list.Add((Join-Path $env:APPDATA 'opencode/opencode.json'))
    }
    $dir = (Get-Location).Path
    while ($dir) {
        $list.Add((Join-Path $dir '.opencode/opencode.jsonc'))
        $list.Add((Join-Path $dir '.opencode/opencode.json'))
        $parent = Split-Path -Parent $dir
        if (-not $parent -or $parent -eq $dir) { break }
        $dir = $parent
    }
    return $list | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -Unique
}

function Get-ConfigCommand([string]$File) {
    $raw = Get-Content -LiteralPath $File -Raw -Encoding UTF8
    if (-not $raw) { return $null }
    $arrays = [regex]::Matches(
        $raw,
        '"command"\s*:\s*\[(.*?)\]',
        [System.Text.RegularExpressions.RegexOptions]::Singleline
    )
    foreach ($match in $arrays) {
        $tokens = @()
        foreach ($s in [regex]::Matches($match.Groups[1].Value, '"((?:[^"\\]|\\.)*)"')) {
            $value = $s.Groups[1].Value
            $value = $value -replace '\\\\', '\'
            $value = $value -replace '\\/', '/'
            $tokens += $value
        }
        if ($tokens | Where-Object { $_ -match 'mcp_server\.py$' }) { return $tokens }
    }
    return $null
}

function Get-McpProcesses {
    $result = @()
    $procs = Get-CimInstance Win32_Process -Filter "Name = 'python.exe' OR Name = 'pythonw.exe'" |
        Where-Object { $_.CommandLine -match 'mcp_server\.py' }
    foreach ($proc in $procs) {
        $cmd = [string]$proc.CommandLine
        $mcp = $null
        foreach ($pattern in @('"(?<p>[^"]*mcp_server\.py)"', '(?<p>(?:[A-Za-z]:[\\/]|\\\\)[^"\s]*mcp_server\.py)')) {
            $m = [regex]::Match($cmd, $pattern)
            if ($m.Success) { $mcp = $m.Groups['p'].Value; break }
        }
        if (-not $mcp) { continue }
        $py = $null
        foreach ($pattern in @('"(?<p>[^"]*pythonw?\.exe)"', '(?<p>[^\s"]*pythonw?\.exe)')) {
            $m = [regex]::Match($cmd, $pattern)
            if ($m.Success) { $py = $m.Groups['p'].Value; break }
        }
        $result += [pscustomobject]@{
            pid = $proc.ProcessId
            mcp_server = Get-FullPath $mcp
            python = Get-FullPath $py
        }
    }
    return $result
}

$processes = @(Get-McpProcesses)
$source = $null
$mcpServer = $null

# 1. Argumento explícito.
if ($Root) {
    $candidate = Get-FullPath $Root
    $mcpServer = Get-ExistingFile (Join-Path $candidate 'mcp_server.py')
    if ($mcpServer) { $Root = Split-Path -Parent $mcpServer; $source = 'argumento -Root' }
    else { $Root = $null }
}

# 2. CRIVONANSKY_PACKS -> pai da pasta packs.
if (-not $Root -and $env:CRIVONANSKY_PACKS) {
    $candidate = Split-Path -Parent $env:CRIVONANSKY_PACKS
    $mcpServer = Get-ExistingFile (Join-Path $candidate 'mcp_server.py')
    if ($mcpServer) { $Root = Split-Path -Parent $mcpServer; $source = 'env:CRIVONANSKY_PACKS' }
}

# 3. Configuração do OpenCode (entrada do servidor MCP).
if (-not $Root) {
    foreach ($cfg in Get-OpenCodeConfigs) {
        $tokens = Get-ConfigCommand $cfg
        if (-not $tokens) { continue }
        $token = $tokens | Where-Object { $_ -match 'mcp_server\.py$' } | Select-Object -First 1
        if (-not $token) { continue }
        $mcpServer = Get-ExistingFile (Get-FullPath $token)
        if ($mcpServer) {
            $Root = Split-Path -Parent $mcpServer
            $source = "opencode:$cfg"
            break
        }
    }
}

# 4. Processo vivo do MCP.
if (-not $Root -and $processes.Count -gt 0) {
    $live = $processes | Where-Object { $_.mcp_server } | Select-Object -First 1
    if ($live) {
        $Root = Split-Path -Parent $live.mcp_server
        $mcpServer = $live.mcp_server
        $source = 'processo MCP'
    }
}

if ($Root) { $Root = Get-FullPath $Root }
if ($Root) { $mcpServer = Get-ExistingFile (Join-Path $Root 'mcp_server.py') }

# Python: argumento -> env -> .venv da raiz -> processo -> PATH.
if (-not $Python) { $Python = $env:CRIVONANSKY_PYTHON }
if (-not $Python -and $Root) {
    $venvPython = Get-ExistingFile (Join-Path $Root '.venv/Scripts/python.exe')
    if ($venvPython) { $Python = $venvPython }
}
if (-not $Python -and $processes.Count -gt 0) {
    $livePy = $processes | Where-Object { $_.python } | Select-Object -First 1
    if ($livePy) { $Python = $livePy.python }
}
if (-not $Python) {
    $command = Get-Command python -ErrorAction SilentlyContinue
    if ($command) { $Python = $command.Source }
}
if ($Python) { $Python = Get-FullPath $Python }

# Launcher e estado.
$cli = $null
if ($Root) {
    $cli = Get-ExistingFile (Join-Path $Root 'crivonansky.cmd')
    if (-not $cli) { $cli = Get-ExistingFile (Join-Path $Root 'Crivonansky.exe') }
}

$state = $env:CRIVONANSKY_HOME
if (-not $state) {
    if ($env:LOCALAPPDATA) { $state = Join-Path $env:LOCALAPPDATA 'crivonansky' }
    elseif ($env:XDG_DATA_HOME) { $state = Join-Path $env:XDG_DATA_HOME 'crivonansky' }
    elseif ($env:USERPROFILE) { $state = Join-Path $env:USERPROFILE '.local/share/crivonansky' }
}

$config = $env:CRIVONANSKY_CONFIG
if (-not $config -and $state) { $config = Join-Path $state 'crivonansky.json' }

$overlay = $null
if ($config) {
    $dir = Split-Path -Parent $config
    $stem = [System.IO.Path]::GetFileNameWithoutExtension($config)
    $overlay = Join-Path $dir ($stem + '.local.json')
}

$allowWrite = $null
if ($null -ne $env:CRIVONANSKY_ALLOW_WRITE -and $env:CRIVONANSKY_ALLOW_WRITE -ne '') {
    $allowWrite = $env:CRIVONANSKY_ALLOW_WRITE -match '^(1|true|yes|on)$'
}
elseif ($config -and (Test-Path -LiteralPath $config -PathType Leaf)) {
    try {
        $data = Get-Content -LiteralPath $config -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($null -ne $data.mcp.allow_write) { $allowWrite = [bool]$data.mcp.allow_write }
    }
    catch { }
}

$matching = @()
if ($mcpServer) {
    $matching = @($processes | Where-Object {
        $_.mcp_server -and ($_.mcp_server -ieq $mcpServer)
    })
}

[pscustomobject]@{
    found = [bool]$Root
    source = $source
    root = $Root
    python = $Python
    mcp_server = $mcpServer
    cli = $cli
    state_dir = $state
    config = $config
    overlay = $overlay
    cwd = (Get-Location).Path
    mcp_running = if ($mcpServer) { $matching.Count -gt 0 } else { $processes.Count -gt 0 }
    mcp_running_any = ($processes.Count -gt 0)
    mcp_processes = @($processes)
    allow_write = $allowWrite
} | ConvertTo-Json -Depth 6
