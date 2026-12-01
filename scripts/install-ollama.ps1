<#
.SYNOPSIS  Baixa, verifica (SHA-256) e instala o Ollama oficial (CLI standalone) sem privilegios de administrador.
.DESCRIPTION
  Fonte oficial: https://github.com/ollama/ollama/releases (asset ollama-windows-amd64.zip, conforme docs.ollama.com/windows).
  Versao fixada no NEXUS Model Registry. Idempotente: se a versao pedida ja esta instalada, nada e baixado.
  Nao altera PATH, servicos, drivers nem configuracoes do sistema.
.PARAMETER InstallDir  Pasta de instalacao (padrao: %LOCALAPPDATA%\NexusAI\ollama)
.PARAMETER ModelsDir   Pasta dos modelos (OLLAMA_MODELS). Padrao: do Ollama (~\.ollama\models)
.PARAMETER Version     Versao (padrao: a fixada em ollama\model-registry\models.json)
.PARAMETER Force       Reinstala mesmo que a versao ja exista
#>
param(
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA 'NexusAI\ollama'),
    [string]$ModelsDir,
    [string]$Version,
    [switch]$Force
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'lib\nexus-common.ps1')

if (-not $Version) { $Version = Get-PinnedOllamaVersion }
$Version = $Version.TrimStart('v')
$exe = Join-Path $InstallDir 'ollama.exe'

if (-not $Force -and (Test-Path $exe)) {
    $current = (& $exe --version 2>&1 | Out-String)
    if ($current -match [regex]::Escape($Version)) {
        Write-Host "Ollama $Version ja instalado em $InstallDir (nada a fazer)."
        $st = Read-OllamaState
        Write-OllamaState @{ install_dir = $InstallDir; models_dir = $(if ($ModelsDir) { $ModelsDir } elseif ($st) { $st.models_dir } else { $null }); version = $Version; installed_at = $(if ($st) { $st.installed_at } else { (Get-Date).ToString('o') }) }
        exit 0
    }
}

if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { Write-Fail "Arquitetura $($env:PROCESSOR_ARCHITECTURE) nao suportada por este script (apenas AMD64)."; exit 2 }

Write-Step "Consultando release oficial v$Version"
$tag = "v$Version"
$release = Invoke-RestMethod -Uri "https://api.github.com/repos/ollama/ollama/releases/tags/$tag" -Headers @{ 'User-Agent' = 'nexus-ai' } -TimeoutSec 30
$asset = $release.assets | Where-Object { $_.name -eq 'ollama-windows-amd64.zip' } | Select-Object -First 1
if (-not $asset) { Write-Fail 'Asset ollama-windows-amd64.zip nao encontrado no release.'; exit 3 }
$expected = ($asset.digest -replace '^sha256:', '').ToLower()
if ($expected.Length -ne 64) { Write-Fail 'Release sem digest SHA-256: nao e possivel verificar integridade. Abortando.'; exit 3 }

# Espaco: download + extracao (estimativa: 2,3x o zip) + margem
$drive = Split-Path -Qualifier $InstallDir
$free = (Get-PSDrive ($drive.TrimEnd(':'))).Free
$need = [long]($asset.size * 2.3) + 1GB
if ($free -lt $need) {
    Write-Fail ("Espaco insuficiente em {0}: livre {1:N1} GB, necessario ~{2:N1} GB. Libere espaco ou use -InstallDir em outro volume." -f $drive, ($free / 1GB), ($need / 1GB))
    exit 4
}

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
$dlDir = Join-Path (Split-Path $InstallDir) 'downloads'
New-Item -ItemType Directory -Force -Path $dlDir | Out-Null
$zip = Join-Path $dlDir "ollama-windows-amd64-$Version.zip"

Write-Step ("Baixando {0} ({1:N0} MB) com retomada automatica" -f $asset.name, ($asset.size / 1MB))
for ($try = 1; $try -le 5; $try++) {
    & curl.exe -L --fail --silent --show-error -C - -o $zip $asset.browser_download_url
    if ($LASTEXITCODE -eq 0) { break }
    Write-Warn "Falha de download (tentativa $try/5, codigo $LASTEXITCODE). Retomando..."
    Start-Sleep -Seconds (3 * $try)
}
if ($LASTEXITCODE -ne 0) { Write-Fail 'Download falhou apos 5 tentativas. Reexecute para retomar.'; exit 5 }

Write-Step 'Verificando SHA-256'
$actual = (Get-FileHash -Algorithm SHA256 $zip).Hash.ToLower()
if ($actual -ne $expected) {
    Remove-Item -Force $zip
    Write-Fail "Hash divergente (esperado $expected, obtido $actual). Arquivo descartado."
    exit 6
}
Write-Host "Integridade confirmada: $actual"

Write-Step "Extraindo em $InstallDir"
if (Test-Path $exe) { Get-Process ollama* -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$InstallDir*" } | Stop-Process -Force }
& tar.exe -xf $zip -C $InstallDir
if ($LASTEXITCODE -ne 0) { Write-Fail 'Falha ao extrair o arquivo.'; exit 7 }
Remove-Item -Force $zip

$ver = (& $exe --version 2>&1 | Out-String).Trim()
if ($ver -notmatch [regex]::Escape($Version)) { Write-Fail "Binario instalado nao reporta a versao $Version : $ver"; exit 8 }
Write-OllamaState @{ install_dir = $InstallDir; models_dir = $ModelsDir; version = $Version; installed_at = (Get-Date).ToString('o'); sha256 = $actual }
Write-Host "Ollama instalado: $ver"
exit 0
