<#
.SYNOPSIS  Baixa os modelos do perfil NEXUS (idempotente) e cria os pacotes de inteligencia por segmento.
.PARAMETER Profile   LIGHT|STANDARD|PROFESSIONAL|ENTERPRISE|AUTO (padrao: NEXUS_INSTALL_PROFILE ou AUTO)
.PARAMETER DryRun    So mostra o plano
.PARAMETER SkipPacks Nao cria os pacotes (Modelfiles) por segmento
#>
param([string]$Profile, [switch]$DryRun, [switch]$SkipPacks)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'lib\nexus-common.ps1')
Import-NexusEnv
if ($Profile) { $env:NEXUS_INSTALL_PROFILE = $Profile }

if (-not (Start-OllamaServer)) { exit 3 }
$g = Get-CliGlobalArgs
$pull = $g + @('pull')
if (-not $DryRun) { $pull += '--yes' }
$rc = Invoke-NexusCli $pull
if ($rc -ne 0) { exit $rc }
if ($DryRun -or $SkipPacks) { exit 0 }
Write-Step 'Criando pacotes de inteligencia por segmento'
exit (Invoke-NexusCli ($g + @('packs', 'build')))
