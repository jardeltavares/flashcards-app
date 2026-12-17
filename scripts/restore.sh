#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
FILE="${1:?Informe o arquivo .sql}"
set -a; source .env; set +a
cat "$FILE" | docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
echo 'Restauração concluída.'
