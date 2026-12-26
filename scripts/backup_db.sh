#!/usr/bin/env bash
# POSIX backup script for Linux/free-tier deployments (NFR-14)
set -euo pipefail

ENV_FILE="${1:-$(dirname "$0")/../backend/.env}"
OUT_DIR="${2:-$(dirname "$0")/../backups}"
RETAIN_DAYS="${3:-14}"

if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi

DB_NAME="${DB_NAME:-campus_qa}"
DB_USER="${DB_USER:-postgres}"
DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-5432}"

mkdir -p "$OUT_DIR"
STAMP="$(date +%Y%m%d_%H%M%S)"
OUT_FILE="${OUT_DIR}/${DB_NAME}_${STAMP}.dump"

PGPASSWORD="${DB_PASSWORD:-}" pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -F c -b -f "$OUT_FILE" "$DB_NAME"
echo "Backup created: $OUT_FILE"

find "$OUT_DIR" -name "${DB_NAME}_*.dump" -type f -mtime +"$RETAIN_DAYS" -delete
