#!/usr/bin/env bash
# NovelNexus MySQL backup (Phase L3.0.1C) — OPERATOR SCRIPT, run on the VM only.
#
# Creates a timestamped, gzipped mysqldump of the Compose MySQL database plus a
# SHA-256 checksum, and verifies the archive integrity before reporting success.
#
# Credentials are read from the environment only (never hard-coded, never printed):
#   MYSQL_ROOT_PASSWORD   required (export it, e.g. from the server-side .env)
# Optional overrides:
#   DB_NAME               database to dump        (default: novelnexus_db)
#   BACKUP_DIR            output directory        (default: ./backups)
#
# Usage:  ./scripts/backup_mysql.sh
# Take a backup before every `alembic upgrade` / image change (see
# reports/L3_0_1C_LOCAL_DEPLOYMENT_PREPARATION.md). Copy backups off-instance.
set -euo pipefail

DB_NAME="${DB_NAME:-novelnexus_db}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"

if [[ -z "${MYSQL_ROOT_PASSWORD:-}" ]]; then
  echo "ERROR: MYSQL_ROOT_PASSWORD is not set in the environment." >&2
  echo "Export it first (e.g. from the server-side .env); it is never hard-coded." >&2
  exit 1
fi

# Refuse to run if the expected Compose service is not up.
if ! docker compose ps --services --filter status=running 2>/dev/null | grep -qx "mysql"; then
  echo "ERROR: Compose 'mysql' service is not running. Aborting." >&2
  exit 1
fi

mkdir -p "${BACKUP_DIR}"
TS="$(date +%Y%m%d-%H%M%S)"
OUT="${BACKUP_DIR}/mysqldump-${DB_NAME}-${TS}.sql.gz"
TMP="${OUT}.tmp"

echo "Dumping database '${DB_NAME}' from Compose mysql service..."
docker compose exec -T mysql \
  mysqldump --single-transaction --routines --triggers --events \
  -uroot -p"${MYSQL_ROOT_PASSWORD}" "${DB_NAME}" \
  | gzip > "${TMP}"
statuses=("${PIPESTATUS[@]}")
if [[ "${statuses[0]}" -ne 0 || "${statuses[1]}" -ne 0 ]]; then
  echo "ERROR: mysqldump/gzip failed (mysqldump=${statuses[0]}, gzip=${statuses[1]}). Partial file removed." >&2
  rm -f "${TMP}"
  exit 1
fi
mv "${TMP}" "${OUT}"

# Verify archive integrity before declaring success; fail loudly if corrupt.
if ! gzip -t "${OUT}"; then
  echo "ERROR: Backup archive failed integrity check: ${OUT}" >&2
  exit 1
fi

if command -v sha256sum >/dev/null 2>&1; then
  sha256sum "${OUT}" > "${OUT}.sha256"
fi

echo "Backup written and verified: ${OUT}"
echo "Size: $(du -h "${OUT}" | cut -f1)"
