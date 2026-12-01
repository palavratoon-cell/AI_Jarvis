<#
.SYNOPSIS  Valida a inteligencia local com testes reais: API, inferencia, embeddings (e pacotes com -Packs).
.DESCRIPTION  Grava evidencias em ollama\bootstrap\validation-report.json. Retorna codigo != 0 se algum teste FALHAR.
#>
param([switch]$Packs, [string]$Profile)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'lib\nexus-common.ps1')
Import-NexusEnv
if ($Profile) { $env:NEXUS_INSTALL_PROFILE = $Profile }
if (-not (Start-OllamaServer)) { exit 3 }
$c = (Get-CliGlobalArgs) + @('validate')
if ($Packs) { $c += '--packs' }
exit (Invoke-NexusCli $c)
