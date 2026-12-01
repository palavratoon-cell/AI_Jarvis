<#
.SYNOPSIS  Diagnostico de hardware e recomendacao de perfil NEXUS (LIGHT/STANDARD/PROFESSIONAL/ENTERPRISE).
.EXAMPLE   .\scripts\check-hardware.ps1 -Json
#>
param([switch]$Json, [string]$DiskPath)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'lib\nexus-common.ps1')
Import-NexusEnv
$cli = @()
if ($DiskPath) { $cli += @('--disk-path', $DiskPath) } else { $cli += (Get-CliGlobalArgs | Where-Object { $_ -ne '' }) }
$cli += 'check'
if ($Json) { $cli += '--json' }
exit (Invoke-NexusCli $cli)
