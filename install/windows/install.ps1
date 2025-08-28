param(
    [switch]$Yes,
    [string]$Url = "wss://example.com/ws",
    [string]$Auth
)

$ErrorActionPreference = 'Stop'

function Ensure-Admin {
    $currentIdentity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal $currentIdentity
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltinRole]::Administrator)) {
        Write-Host "Re-launching with admin rights..."
        $psi = New-Object System.Diagnostics.ProcessStartInfo "powershell"
        $psi.Arguments = "-ExecutionPolicy Bypass -File `"$PSCommandPath`" $($MyInvocation.BoundParameters.GetEnumerator() | % { '-'+$_.Key + ' ' + ('"'+$_.Value+'"') })"
        $psi.Verb = "runas"
        [System.Diagnostics.Process]::Start($psi) | Out-Null
        exit 0
    }
}

if (-not $Yes) {
    $consent = Read-Host "This will install Company Agent as a Windows Service and enable auto-start. Proceed? (y/N)"
    if ($consent -notin @('y','Y','yes','YES')) { Write-Host 'Aborted.'; exit 1 }
}

Ensure-Admin

$ProgramFiles = ${env:ProgramFiles}
$InstallDir = Join-Path $ProgramFiles 'Company\Agent'
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null

# Locate agent.exe next to this script or parent bin
$scriptDir = Split-Path -Parent $PSCommandPath
$rootDir = Split-Path -Parent $scriptDir
$candidate1 = Join-Path $rootDir 'bin\agent.exe'
$candidate2 = Join-Path $rootDir 'agent.exe'
if (Test-Path $candidate1) { Copy-Item $candidate1 (Join-Path $InstallDir 'agent.exe') -Force }
elseif (Test-Path $candidate2) { Copy-Item $candidate2 (Join-Path $InstallDir 'agent.exe') -Force }
else { throw 'agent.exe not found. Build first.' }

$exe = Join-Path $InstallDir 'agent.exe'
$serviceName = 'CompanyAgent'

if (Get-Service -Name $serviceName -ErrorAction SilentlyContinue) {
    sc.exe stop $serviceName | Out-Null
    sc.exe delete $serviceName | Out-Null
}

$binPath = if ($Auth) { '"'+$exe+'" -url "'+$Url+'" -auth "'+$Auth+'"' } else { '"'+$exe+'" -url "'+$Url+'"' }
sc.exe create $serviceName binPath= $binPath start= auto | Out-Null
sc.exe description $serviceName "Company Agent" | Out-Null
sc.exe start $serviceName | Out-Null

Write-Host "Installed and started Windows Service: $serviceName"

