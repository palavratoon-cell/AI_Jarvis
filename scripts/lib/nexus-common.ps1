# Funcoes comuns dos scripts NEXUS (PowerShell 5.1+). Arquivo ASCII de proposito (PS 5.1 le UTF-8 sem BOM como ANSI).
Set-StrictMode -Version 2.0

$script:NexusRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path

function Get-NexusRoot { return $script:NexusRoot }

function Write-Step([string]$Message) { Write-Host "==> $Message" -ForegroundColor Cyan }
function Write-Warn([string]$Message) { Write-Host "AVISO: $Message" -ForegroundColor Yellow }
function Write-Fail([string]$Message) { Write-Host "ERRO: $Message" -ForegroundColor Red }

function Import-NexusEnv {
    # Carrega KEY=VALUE de .env (raiz) sem sobrescrever variaveis ja definidas e sem executar nada.
    $file = Join-Path $script:NexusRoot '.env'
    if (-not (Test-Path $file)) { return }
    foreach ($line in Get-Content $file) {
        $t = $line.Trim()
        if ($t -eq '' -or $t.StartsWith('#')) { continue }
        $i = $t.IndexOf('=')
        if ($i -lt 1) { continue }
        $k = $t.Substring(0, $i).Trim()
        $v = $t.Substring($i + 1).Trim().Trim('"')
        if ($k -match '^[A-Z0-9_]+$' -and -not [Environment]::GetEnvironmentVariable($k, 'Process') -and $v -ne '') {
            [Environment]::SetEnvironmentVariable($k, $v, 'Process')
        }
    }
}

function Get-StatePath { return (Join-Path $script:NexusRoot 'ollama\bootstrap\state.json') }

function Read-OllamaState {
    $p = Get-StatePath
    if (Test-Path $p) { return (Get-Content -Raw $p | ConvertFrom-Json) }
    return $null
}

function Write-OllamaState($State) {
    $p = Get-StatePath
    New-Item -ItemType Directory -Force -Path (Split-Path $p) | Out-Null
    $State | ConvertTo-Json | Set-Content -Encoding UTF8 $p
}

function Get-OllamaBaseUrl {
    if ($env:OLLAMA_BASE_URL) { return $env:OLLAMA_BASE_URL.TrimEnd('/') }
    return 'http://127.0.0.1:11434'
}

function Get-OllamaExe {
    $state = Read-OllamaState
    if ($state -and $state.install_dir) {
        $exe = Join-Path $state.install_dir 'ollama.exe'
        if (Test-Path $exe) { return $exe }
    }
    $cmd = Get-Command ollama -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $std = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
    if (Test-Path $std) { return $std }
    return $null
}

function Get-PinnedOllamaVersion {
    $reg = Get-Content -Raw (Join-Path $script:NexusRoot 'ollama\model-registry\models.json') | ConvertFrom-Json
    return $reg.ollama.pinned_version
}

function Test-OllamaUp {
    try { return (Invoke-RestMethod -Uri "$(Get-OllamaBaseUrl)/api/version" -TimeoutSec 3).version } catch { return $null }
}

function Start-OllamaServer {
    $up = Test-OllamaUp
    if ($up) { Write-Host "Ollama $up ja esta em execucao em $(Get-OllamaBaseUrl)"; return $true }
    $exe = Get-OllamaExe
    if (-not $exe) { Write-Fail 'Ollama nao instalado. Execute scripts\install-ollama.ps1'; return $false }
    $state = Read-OllamaState
    # A API nunca e exposta fora do loopback por padrao (nao expor a porta 11434 na internet).
    if (-not $env:OLLAMA_HOST) { $env:OLLAMA_HOST = '127.0.0.1:11434' }
    if ($state -and $state.models_dir -and -not $env:OLLAMA_MODELS) { $env:OLLAMA_MODELS = $state.models_dir }
    $logDir = Join-Path $script:NexusRoot 'ollama\bootstrap\logs'
    New-Item -ItemType Directory -Force -Path $logDir | Out-Null
    Write-Step "Iniciando $exe serve"
    Start-Process -FilePath $exe -ArgumentList 'serve' -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logDir 'ollama.out.log') -RedirectStandardError (Join-Path $logDir 'ollama.err.log') | Out-Null
    for ($i = 0; $i -lt 60; $i++) {
        Start-Sleep -Seconds 1
        $v = Test-OllamaUp
        if ($v) { Write-Host "API disponivel (Ollama $v)"; return $true }
    }
    Write-Fail "API nao respondeu em 60s. Veja $logDir"
    return $false
}

function Get-NexusPython {
    $venv = Join-Path $script:NexusRoot 'ai-core\.venv\Scripts\python.exe'
    if (Test-Path $venv) { return $venv }
    Write-Step 'Criando ambiente Python do ai-core (.venv)'
    $py = $null
    foreach ($c in @('py', 'python')) {
        $cmd = Get-Command $c -ErrorAction SilentlyContinue
        if ($cmd -and $cmd.Source -notmatch 'WindowsApps') { $py = $cmd.Source; break }
    }
    if (-not $py) { throw 'Python 3.11+ nao encontrado. Instale (winget install Python.Python.3.12).' }
    $args2 = @('-m', 'venv', (Join-Path $script:NexusRoot 'ai-core\.venv'))
    if ((Split-Path $py -Leaf) -eq 'py.exe') { $args2 = @('-3') + $args2 }
    & $py @args2 | Out-Host
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao criar a venv.' }
    & $venv -m pip install --quiet -r (Join-Path $script:NexusRoot 'ai-core\requirements.txt') | Out-Host
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar dependencias do ai-core.' }
    return $venv
}

function Invoke-NexusCli([string[]]$CliArgs) {
    $python = Get-NexusPython
    Push-Location (Join-Path $script:NexusRoot 'ai-core')
    try {
        $env:PYTHONUTF8 = '1'
        & $python -m nexus_ai.ollama.cli @CliArgs | Out-Host
        return $LASTEXITCODE
    } finally { Pop-Location }
}

function Get-CliGlobalArgs {
    $a = @('--base-url', (Get-OllamaBaseUrl))
    if ($env:NEXUS_INSTALL_PROFILE -and $env:NEXUS_INSTALL_PROFILE -ne 'AUTO') { $a += @('--profile', $env:NEXUS_INSTALL_PROFILE) }
    $state = Read-OllamaState
    if ($state -and $state.models_dir) { $a += @('--disk-path', $state.models_dir) }
    return $a
}
