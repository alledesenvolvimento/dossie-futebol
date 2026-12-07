#!/usr/bin/env bash
set -euo pipefail

# Uso na VPS: /opt/dossie-futebol/codigo/infra/backup-postgres.sh
DEST_DIR="${1:-/opt/dossie-futebol/backup}"
mkdir -p "$DEST_DIR"
chmod 700 "$DEST_DIR"

ENV_FILE="/opt/dossie-futebol/.env"
if [ ! -f "$ENV_FILE" ]; then
  echo "Arquivo $ENV_FILE não encontrado." >&2
  exit 1
fi

set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

STAMP="$(date +%Y-%m-%d_%H-%M-%S)"
OUT_FILE="$DEST_DIR/${POSTGRES_DB}_${STAMP}.sql.gz"

docker exec dossie-prod-postgres pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | gzip > "$OUT_FILE"
chmod 600 "$OUT_FILE"

find "$DEST_DIR" -name "*.sql.gz" -type f -mtime +14 -delete
echo "Backup concluído: $OUT_FILE"
