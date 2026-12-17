#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
cp -n .env.example .env || true
echo "Edite o arquivo .env com senhas fortes antes de iniciar."
docker compose pull
docker compose up -d --build
docker compose ps
