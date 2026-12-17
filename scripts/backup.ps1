$ErrorActionPreference = 'Stop'
$envFile = Join-Path $PSScriptRoot '..\.env'
if (-not (Test-Path $envFile)) { throw 'Arquivo .env não encontrado.' }
Get-Content $envFile | ForEach-Object {
    if ($_ -match '^\s*([^#=]+)=(.*)$') {
        $key = $Matches[1].Trim()
        $value = $Matches[2].Trim().Trim('"')
        [Environment]::SetEnvironmentVariable($key, $value)
    }
}
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$backupDir = Join-Path $PSScriptRoot '..\backups'
if (-not (Test-Path $backupDir)) { New-Item -ItemType Directory -Path $backupDir | Out-Null }
$file = Join-Path $backupDir "flashcards_$stamp.sql"
docker compose exec -T db pg_dump -U $env:POSTGRES_USER -d $env:POSTGRES_DB > $file
Write-Host "Backup criado: $file"
