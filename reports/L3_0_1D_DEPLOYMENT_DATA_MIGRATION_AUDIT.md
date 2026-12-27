# Phase L3.0.1D — Deployment Data Migration & Preflight Gap Audit

Date: 2026-12-11
Mode: **READ-ONLY.** No files modified other than this report; no DB connections,
no `.env` access, no Docker/builds, no Git mutations, no live calls. Sources audited
in full: `scripts/backup_mysql.sh`, `scripts/restore_mysql.sh`,
`scripts/import_seed_catalog.py`, `alembic/versions/*`, `docker-compose.yml`,
`Dockerfile`, `.dockerignore`, `.gitignore`.

**Overall: PASS WITH LIMITATIONS.** The existing 49-book catalog *can* be transferred
faithfully via whole-database dump/restore — nothing in the scripts' design prevents
it. What was missing (and is supplied in §4) is the explicit initial-transfer runbook:
dump acquisition from the *local* DB, ordering vs. first backend start, and pre-restore
dump inspection. No code changes are required; the gaps are procedural + a few
fail-safe-direction script limitations (§2).

---

## 1. Existing MySQL data migration — PASS WITH LIMITATIONS

**Verified facts**

- **Completeness**: `scripts/backup_mysql.sh:39-42` runs a plain whole-database
  `mysqldump` (all tables: books, book_details, genres/themes/tags + join tables, users,
  profiles, library, preferences, `alembic_version`) with `--single-transaction
  --routines --triggers --events`. The schema contains no views/triggers/routines/events
  (grep-verified across `alembic/versions/`), so `--routines/--triggers/--events` are
  harmless no-ops today. The Alembic chain is linear `0001_baseline → … →
  0005_book_details` (verified `revision`/`down_revision` in all five files), and the
  live DB is at `0005_book_details` (L2.3/L2.7 read-only checks) — a dump therefore
  carries `alembic_version=0005`, so the backend's `alembic upgrade head` on the VM is
  a **no-op after restore** (no schema drift, no re-migration of restored data).
- **Restore into a fresh MySQL 8 works** provided ordering is respected (§4): the
  standard mysqldump output (default flags in the script) includes
  `DROP TABLE IF EXISTS`, session `FOREIGN_KEY_CHECKS=0` guards, explicit ids with
  `AUTO_INCREMENT` next-values, and per-table charset/collation — i.e. it recreates the
  schema and data identically on an **empty** database created by the compose
  `MYSQL_DATABASE` init. `scripts/restore_mysql.sh:66-67` pipes it into the named DB.
- **Empty-target handling**: the script does not `CREATE DATABASE` — it relies on the
  compose entrypoint having created `DB_NAME` on first init (`docker-compose.yml:17`).
  If the DB doesn't exist, `mysql` errors and the script exits non-zero (fail-safe,
  if cryptic). The runbook (§4) starts `mysql` first for exactly this reason.
- **Survival of catalog+metadata**: yes — dump path preserves all 49 books, 46
  book_details rows, terms, provenance, users/profiles/library data, and id sequences.
  The seed-importer path (below) would **not** preserve users/profiles/zero-book genre
  rows — acceptable only as a fallback.
- **Seed importer as alternative path** (`scripts/import_seed_catalog.py:23-44`):
  dry-run default, `--execute` transactional, refuses pre-`0005` DBs. On the VM it
  would need (a) migration applied (backend start does this), (b) the seed file present
  in the container. **Gap**: `data/catalog_seed_50.json` is **gitignored**
  (`.gitignore:40 data/`; `git ls-files -- data` is empty), so a fresh VM checkout does
  **not** contain it — operator must `scp` it (and `docker compose cp` / rebuild, since
  `.dockerignore` excludes `chroma_data`, `logs`, `.env` but *not* `data/` — a build
  after copying would bake it into the image; harmless, it's public catalog data).
  Importer reproduces only the 46-book catalog slice.
- **Version/charset/collation/SQL-mode/FK risks**: source and target are both MySQL
  8.0 (target: `mysql:8.0` image, §L3.0.1B arm64-verified) — minor 8.0.x differences
  are dump-compatible. Table-level utf8mb4 DDL in the dump recreates collations
  verbatim regardless of server defaults. Dump sets session SQL mode/FK-check guards,
  so server-default differences don't corrupt the load. Two inspection items remain
  (**assumptions to verify on the actual dump**, §4 step 8): `GTID_PURGED` statements
  (only emitted if the *source* had GTID enabled — docker `mysql:8.0` defaults it OFF;
  a host-installed source might differ) and `DEFINER=` clauses (no views/routines in
  schema → expected absent).

**Assumption flagged**: *how* the current local database is hosted (compose service vs
host-installed MySQL) was not inspected (no DB connections allowed). The provided
backup script only works against a **Compose** MySQL (`docker compose exec mysql`,
`backup_mysql.sh:28,39`). If the live local DB is host-installed, the initial dump must
be taken with an equivalent direct `mysqldump` invocation (same flags) — specified in
the runbook; the VM-side restore path is unaffected either way.

## 2. Backup/restore script audit — PASS WITH LIMITATIONS

Line-level findings (all fail-safe in direction; limitations noted):

| Area | Finding |
|---|---|
| Password handling | Read from host **shell env only** (`backup_mysql.sh:21`, `restore_mysql.sh:32`); never hard-coded, never printed; scripts do **not** source `.env` — operator must export the same `MYSQL_ROOT_PASSWORD` as the VM's server-side `.env` (mismatch → auth error → non-zero exit, safe). **Limitation**: password is passed as `-p"..."` argv (`backup:41`, `restore:67`) — visible in host/container process lists while running. Acceptable on a single-operator VM; harder alternative (container-side `MYSQL_PWD`/defaults file) is a later-phase option |
| TTY corruption | **None**: both scripts use `docker compose exec -T` (`backup:39`, `restore:67`) → no pseudo-TTY allocation; binary stdout streams cleanly into gzip/mysql. mysqldump's password warning goes to stderr, never into the archive |
| Pipeline exit codes | `PIPESTATUS` checked for both stages (`backup:43-48`, `restore:68-73`). **Nuance**: with `set -o pipefail` + `set -e` (line 16/22), a failed pipeline exits *before* the explicit check — outcome is still non-zero/safe, but the partial `.tmp` cleanup and friendly message may be skipped (harmless leftover `.tmp`, next run uses a new timestamp) |
| gzip/SHA-256 | `gzip -t` verification before success declared (`backup:52`) and before any restore touch (`restore:48`). SHA-256 sidecar written when `sha256sum` exists (`backup:57-59`); restore verifies **only if sidecar exists** (`restore:53`) — copying just the `.gz` silently skips checksum verification (**limitation**; runbook transfers both files). Sidecar records the path as given at backup time, so verification can false-refuse if the file was moved/renamed — fails safe (refusal), may annoy |
| Restore safeguards | Exact-match `CONFIRM_RESTORE_DB=$DB_NAME` required (`restore:37`); arg/existence/integrity checks all precede DB contact; `mysql` service-running precheck (`restore:60`). **Limitation**: script does not itself verify backend/frontend are stopped — documented operator step (header :13-15). No `--force`: first SQL error aborts mid-restore → partial state possible → header/runbook require fresh pre-restore backup |
| Missing vars/files | All fail fast with messages before side effects (`backup:21-25,28-31`; `restore:26-46`), including unset/empty password under `set -u` (guarded with `:-`) |
| Empty-target restore | Assumes DB exists (compose init); missing DB → loud mysql error + non-zero exit (see §1) |

## 3. Docker Compose validation gap — PASS WITH LIMITATIONS

`docker compose config` has **never been run** against the hardened file (no Docker
CLI on the authoring workstation — L3.0.1C substituted PyYAML structural assertions).
YAML syntax is proven; Docker-Compose-specific semantics are not. Exact first-session
commands are in §4 (steps 5–7). Compose behaviors verified from source that affect
startup, and their failure modes:

- **Env interpolation**: `${MYSQL_ROOT_PASSWORD:?}`, `${DB_PASSWORD:?}`,
  `${JWT_SECRET_KEY:?}` (`docker-compose.yml:16,19,32-33,43`) → `docker compose up`
  fails fast with a clear message if the server-side `.env` lacks them (by design —
  first thing to check if `up` refuses to start). `APP_DOMAIN` defaults to `localhost`
  (no failure). `DEBUG` defaults to `release`→False via compose + the settings parser
  (`backend/core/config.py:114-124`) ✓.
- **Ordering/healthchecks**: backend waits for healthy MySQL; frontend waits for healthy
  backend; healthcheck paths are real endpoints (`/health` `backend/main.py:52`,
  Streamlit `/_stcore/health`). Requires Compose v2 (`condition: service_healthy`) —
  the runbook installs the current plugin and checks `docker compose version` first.
- **Resource limits**: `deploy.resources.limits` (mysql 2G, backend 1G, frontend 2G,
  caddy 256M) — honored as limits by Compose v2 non-swarm; on a 12 GB A1 there is
  headroom; on a 6 GB variant the ceilings still fit but leave less burst room.
- **Caddy hostname**: `{$APP_DOMAIN:localhost}` (`Caddyfile`); an invalid `APP_DOMAIN`
  (scheme/port/typos) fails Caddy config load → validate with
  `docker compose exec caddy caddy validate --config /etc/caddy/Caddyfile` (in runbook).
  Caddy also needs DNS + 80/443 reachable for ACME on a real domain.
- **Volumes/ports**: `mysql_data`, `caddy_data`, `caddy_config` declared ✓;
  `./Caddyfile` bind mount requires running compose from the repo root ✓ (runbook `cd`s);
  host port conflicts on 80/443 (e.g. a distro web server) would block Caddy — preflight
  `ss` check in runbook.
- **`host.docker.internal` default** (`AI_OLLAMA_BASE_URL`, :50): on Linux it may not
  resolve without `host-gateway` — **irrelevant** with AI flags off (never dialed).

## 4. First-deployment sequence (runbook — for the later implementation phase)

Legend: **[SAFE]** read-only diagnostics · **[OPERATOR]** requires operator approval/
action (mutating). No step below was executed in this audit.

1. **[OPERATOR]** Provision Oracle A1 VM (Ubuntu ARM64, `VM.Standard.A1.Flex`
   2 OCPU/12 GB), static public IP; security list: 22 (operator IP only, key auth),
   80+443 public, 3306/8000/8501 closed. Point DNS `APP_DOMAIN` A-record at the VM.
2. **[OPERATOR]** Install Docker Engine + Compose v2 plugin on the VM.
   **[SAFE]** `docker --version && docker compose version`
3. **[OPERATOR]** Clone repo to the VM (record the commit); `cd` to repo root.
4. **[OPERATOR]** Create server-side `.env` (mode 600) with the variable *names* listed
   in `reports/L3_0_1C_LOCAL_DEPLOYMENT_PREPARATION.md` (fresh `JWT_SECRET_KEY`,
   DB passwords, `DEBUG=release`, `APP_DOMAIN=<domain>`, all AI flags `false`/unset).
   **[SAFE]** `ls -l .env` (permissions only — never print contents).
5. **[SAFE]** `docker compose config --quiet` (syntax + interpolation; exit code only —
   full `config` output contains resolved secrets: view only in the VM terminal,
   never copy into tickets/logs). Fix any missing-var errors here, before any `up`.
6. **[SAFE]** `docker compose config --services` (expect `mysql backend frontend caddy`)
   and `ss -lntp` port-conflict precheck for 80/443.
7. **[OPERATOR]** `docker compose build` — **ARM64 gate**: watch `pyarrow`,
   `argon2-cffi`, `pydantic-core` wheels (§L3.0.1B); stop on any source-build failure
   needing Rust and resolve before proceeding.
8. **[OPERATOR — local workstation]** Produce the initial catalog dump from the
   *current* local DB: if it runs as the local Compose service, run
   `scripts/backup_mysql.sh` there; if it's a host MySQL, run the equivalent direct
   `mysqldump --single-transaction --routines --triggers --events -u<user> -p
   novelnexus_db | gzip > mysqldump-novelnexus_db-<ts>.sql.gz` (same flags, no other
   changes). **[SAFE]** `gzip -t` + `sha256sum -c` verify; `gunzip -c … | grep -iE
   'GTID_PURGED|DEFINER'` inspection (expect no GTID lines; investigate if found).
9. **[OPERATOR]** Transfer dump **and** `.sha256` to the VM (`scp`); re-verify
   `gzip -t` + `sha256sum -c` on the VM. (Fallback only: also `scp
   data/catalog_seed_50.json` if you intend the seed-import path instead.)
10. **[OPERATOR]** `docker compose up -d mysql`; wait for healthy
    (**[SAFE]** `docker compose ps`). This initializes the empty `novelnexus_db`.
    Do **not** start backend yet — restore must precede first backend boot.
11. **[OPERATOR]** Export VM `MYSQL_ROOT_PASSWORD` (same value as server `.env`) in the
    shell, then:
    `CONFIRM_RESTORE_DB=novelnexus_db ./scripts/restore_mysql.sh backups/<dump>.sql.gz`
    **[SAFE]** verify via `docker compose exec mysql mysql -uroot -p… -e "SELECT
    COUNT(*) FROM books; SELECT version_num FROM alembic_version;"` (expect 49 / 0005).
12. **[OPERATOR]** `docker compose up -d backend frontend caddy`;
    **[SAFE]** `docker compose ps` (all healthy), validate Caddy:
    `docker compose exec caddy caddy validate --config /etc/caddy/Caddyfile`.
13. **[SAFE/OPERATOR]** HTTPS verification: `curl -I https://$APP_DOMAIN` (expect
    Streamlit 200 after ACME issuance; first-cert issuance can take a minute).
    Browser smoke: register/login (password auth), run a recommendation search
    (expect `mode=deterministic_fallback`), check profile/library flows.
14. **[OPERATOR]** Backup verification + restore drill: run `scripts/backup_mysql.sh`
    on the VM (validates the whole loop end-to-end), copy it off-instance, and perform
    one documented restore into a scratch database (or the §3 procedure from L3.0.1C)
    before calling the deployment "backed up". Set nightly backup cron.

**Ordering invariants**: restore (11) before backend first start (12) so Alembic is a
no-op on restored schema; backups taken before every future upgrade; app services
stopped during any later restore.

## Section verdicts

| Section | Verdict |
|---|---|
| 1. Existing MySQL data migration | **PASS WITH LIMITATIONS** (dump path preserves everything incl. `alembic_version`; initial-transfer runbook was missing → supplied in §4; GTID/DEFINER/local-hosting assumptions to confirm on the real dump) |
| 2. Backup/restore script audit | **PASS WITH LIMITATIONS** (fail-safe throughout; password-in-argv, optional-checksum skip, pipefail-masks-message, sidecar-path brittleness — none corrupts or silently loses data) |
| 3. Compose validation gap | **PASS WITH LIMITATIONS** (`docker compose config` never run — YAML-proven only; exact VM commands specified; known fail-fast behaviors are safe) |
| 4. First-deployment sequence | **PASS WITH LIMITATIONS** (complete ordered runbook provided; execution is a later, operator-approved phase) |

**Concrete blockers before first deployment** (all operator/procedural, no code fixes):
(1) obtain + verify the initial local dump (hosting-dependent command, §4 step 8);
(2) dump inspection for `GTID_PURGED`/`DEFINER`; (3) transfer dump+sidecar and re-verify
on VM; (4) shell-export `MYSQL_ROOT_PASSWORD` matching VM `.env`; (5) restore-before-
backend ordering; (6) `docker compose config` + ARM64 build gate on the VM;
(7) Caddy `validate` + DNS/ACME check. The catalog will **not** be lost if §4 is
followed; the one way to launch empty is starting the backend on a fresh volume and
never restoring — step 10/11 ordering exists precisely to prevent that.

*Verified facts vs assumptions*: script/compose/migration behaviors above are quoted
from source; mysqldump default output traits (DROP TABLE/FK guards/AUTO_INCREMENT) are
documented tool defaults; GTID state and local DB hosting arrangement are explicitly
**assumptions** flagged for operator confirmation at §4 steps 8/11. STOP — audit only,
nothing implemented or executed.
