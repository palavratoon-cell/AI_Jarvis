<#
.SYNOPSIS  Implantacao da inteligencia local NEXUS: diagnostico -> instalar Ollama -> iniciar -> baixar modelos -> pacotes -> validar -> gateway.
.PARAMETER Profile      Perfil (padrao AUTO = recomendado pelo diagnostico)
.PARAMETER InstallDir   Pasta do Ollama
.PARAMETER ModelsDir    Pasta dos modelos
.PARAMETER AssumeYes    Autoriza downloads sem perguntar (necessario em modo nao interativo)
.PARAMETER SkipPacks    Nao cria os pacotes por segmento
#>
param([string]$Profile, [string]$InstallDir, [string]$ModelsDir, [switch]$AssumeYes, [switch]$SkipPacks)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'lib\nexus-common.ps1')
Import-NexusEnv
if ($Profile) { $env:NEXUS_INSTALL_PROFILE = $Profile }

Write-Step '1/6 Diagnostico de hardware'
& (Join-Path $PSScriptRoot 'check-hardware.ps1')
if ($LASTEXITCODE -ne 0) { Write-Fail 'Hardware abaixo do minimo de qualquer perfil.'; exit 2 }

Write-Step '2/6 Plano de instalacao'
$g = Get-CliGlobalArgs
Invoke-NexusCli ($g + @('plan')) | Out-Null
if (-not $AssumeYes) {
    $ans = Read-Host 'Baixar/instalar o que foi planejado? (s/N)'
    if ($ans -notmatch '^(s|sim|y|yes)$') { Write-Host 'Cancelado pelo usuario. Nada foi alterado.'; exit 0 }
}

Write-Step '3/6 Instalar Ollama (oficial, verificado por SHA-256)'
$ip = @{}
if ($InstallDir) { $ip.InstallDir = $InstallDir }
if ($ModelsDir) { $ip.ModelsDir = $ModelsDir }
if (-not (Get-OllamaExe) -or $InstallDir) {
    & (Join-Path $PSScriptRoot 'install-ollama.ps1') @ip
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} else { Write-Host "Ollama ja disponivel: $(Get-OllamaExe)" }

Write-Step '4/6 Modelos e pacotes'
$dp = @{}
if ($SkipPacks) { $dp.SkipPacks = $true }
& (Join-Path $PSScriptRoot 'download-models.ps1') @dp
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Step '5/6 Validacao real (inferencia + embeddings)'
& (Join-Path $PSScriptRoot 'validate-models.ps1')
$validation = $LASTEXITCODE

Write-Step '6/6 Configuracao do Model Gateway (ai-core\config\models.json)'
$rc = Invoke-NexusCli ((Get-CliGlobalArgs) + @('gen-config', '--output', 'config/models.json'))
if ($rc -ne 0) { exit $rc }
if ($validation -ne 0) { Write-Fail 'Validacao FALHOU: veja ollama\bootstrap\validation-report.json'; exit $validation }
Write-Host 'NEXUS: inteligencia local instalada e validada.' -ForegroundColor Green
exit 0
