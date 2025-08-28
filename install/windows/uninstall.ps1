param()

$ErrorActionPreference = 'Stop'

$serviceName = 'CompanyAgent'
if (Get-Service -Name $serviceName -ErrorAction SilentlyContinue) {
    sc.exe stop $serviceName | Out-Null
    sc.exe delete $serviceName | Out-Null
}

$installDir = Join-Path ${env:ProgramFiles} 'Company\Agent'
if (Test-Path $installDir) { Remove-Item $installDir -Recurse -Force }

Write-Host 'Uninstalled Company Agent.'

