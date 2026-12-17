$ErrorActionPreference = 'Stop'
Copy-Item -Force (Join-Path $PSScriptRoot '..\.env.example') (Join-Path $PSScriptRoot '..\.env') -ErrorAction SilentlyContinue
Write-Host 'Edite o arquivo .env com senhas fortes antes de iniciar.'
docker compose pull
docker compose up -d --build
docker compose ps
