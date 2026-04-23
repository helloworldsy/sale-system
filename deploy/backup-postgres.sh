#!/usr/bin/env bash
# Dump Postgres from the production compose stack to ./data/backups/
# Usage (from repo root, with stack running):
#   ./deploy/backup-postgres.sh
# Cron example: 0 3 * * * cd /opt/sale_system && ./deploy/backup-postgres.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"
BACKUP_DIR="${BACKUP_DIR:-$ROOT/data/backups}"
mkdir -p "$BACKUP_DIR"

stamp="$(date +%Y%m%d-%H%M%S)"
out="$BACKUP_DIR/backup-${stamp}.sql.gz"

docker compose -f "$COMPOSE_FILE" exec -T postgres \
  sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' | gzip >"$out"

echo "Wrote $out"
