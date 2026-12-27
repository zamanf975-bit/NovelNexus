#!/usr/bin/env bash
# NovelNexus MySQL restore (Phase L3.0.1C) — DESTRUCTIVE OPERATOR SCRIPT.
#
# Restores a gzipped mysqldump (created by scripts/backup_mysql.sh) into the
# Compose MySQL database. THIS OVERWRITES THE TARGET DATABASE'S DATA.
#
# Safety gates (all required):
#   1. A backup file argument that exists and passes `gzip -t` verification.
#   2. CONFIRM_RESTORE_DB environment variable exactly equal to DB_NAME.
#   3. MYSQL_ROOT_PASSWORD set in the environment (never hard-coded/printed).
#
# Before restoring:
#   - Take a FRESH backup of the current state (scripts/backup_mysql.sh).
#   - Stop the app:  docker compose stop backend frontend caddy
#   - Verify the backup file + checksum (.sha256) from when it was taken.
#
# Usage:
#   CONFIRM_RESTORE_DB=novelnexus_db MYSQL_ROOT_PASSWORD=... \
#     ./scripts/restore_mysql.sh backups/mysqldump-novelnexus_db-YYYYMMDD-HHMMSS.sql.gz
# After restoring: docker compose up -d (backend re-runs `alembic upgrade head`),
# then verify GET /health/database and smoke-test login + search.
set -euo pipefail

DB_NAME="${DB_NAME:-novelnexus_db}"

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <backup.sql.gz>" >&2
  exit 1
fi
BACKUP_FILE="$1"

if [[ -z "${MYSQL_ROOT_PASSWORD:-}" ]]; then
  echo "ERROR: MYSQL_ROOT_PASSWORD is not set in the environment." >&2
  exit 1
fi

if [[ "${CONFIRM_RESTORE_DB:-}" != "${DB_NAME}" ]]; then
  echo "ERROR: Refusing to restore. Set CONFIRM_RESTORE_DB=${DB_NAME} to confirm" >&2
  echo "that overwriting database '${DB_NAME}' is intentional." >&2
  exit 1
fi

if [[ ! -f "${BACKUP_FILE}" ]]; then
  echo "ERROR: Backup file not found: ${BACKUP_FILE}" >&2
  exit 1
fi

if ! gzip -t "${BACKUP_FILE}"; then
  echo "ERROR: Backup archive failed integrity check, refusing to restore: ${BACKUP_FILE}" >&2
  exit 1
fi

if [[ -f "${BACKUP_FILE}.sha256" ]] && command -v sha256sum >/dev/null 2>&1; then
  if ! (cd "$(dirname "${BACKUP_FILE}")" && sha256sum -c "$(basename "${BACKUP_FILE}").sha256" >/dev/null); then
    echo "ERROR: Backup checksum mismatch, refusing to restore: ${BACKUP_FILE}" >&2
    exit 1
  fi
fi

if ! docker compose ps --services --filter status=running 2>/dev/null | grep -qx "mysql"; then
  echo "ERROR: Compose 'mysql' service is not running. Aborting." >&2
  exit 1
fi

echo "Restoring '${BACKUP_FILE}' INTO database '${DB_NAME}' (destructive)..."
gunzip -c "${BACKUP_FILE}" \
  | docker compose exec -T mysql mysql -uroot -p"${MYSQL_ROOT_PASSWORD}" "${DB_NAME}"
statuses=("${PIPESTATUS[@]}")
if [[ "${statuses[0]}" -ne 0 || "${statuses[1]}" -ne 0 ]]; then
  echo "ERROR: restore failed (gunzip=${statuses[0]}, mysql=${statuses[1]})." >&2
  echo "The database may be in a partial state — restore from the pre-restore backup." >&2
  exit 1
fi

echo "Restore completed. Next: docker compose up -d, then verify /health/database."
