param([Parameter(Mandatory=$true)][string]$File)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path $File)) { throw "Arquivo não encontrado: $File" }
$envFile = Join-Path $PSScriptRoot '..\.env'
if (-not (Test-Path $envFile)) { throw 'Arquivo .env não encontrado.' }
Get-Content $envFile | ForEach-Object {
    if ($_ -match '^\s*([^#=]+)=(.*)$') {
        [Environment]::SetEnvironmentVariable($Matches[1].Trim(), $Matches[2].Trim().Trim('"'))
    }
}
Get-Content $File | docker compose exec -T db psql -U $env:POSTGRES_USER -d $env:POSTGRES_DB
Write-Host 'Restauração concluída.'
