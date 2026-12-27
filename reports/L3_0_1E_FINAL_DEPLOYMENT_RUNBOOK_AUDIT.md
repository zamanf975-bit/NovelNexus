# Phase L3.0.1E — Final Deployment Runbook Audit

Date: 2026-12-11
Mode: **READ-ONLY / documentation-only.** No files modified other than this report;
no `.env` access, no DB connections/writes, no Docker/Compose/builds, no remote/cloud
access, no migrations/imports, no live/metered API calls, no Git mutations, no installs.
Sources audited in full: `backend/core/config.py`, `backend/core/database.py`,
`alembic/env.py`, `README.md` (local-MySQL, local-run, and Docker sections),
`docker-compose.yml`, `Dockerfile`, `Caddyfile`, `scripts/backup_mysql.sh`,
`scripts/restore_mysql.sh`, `reports/L3_0_1C_LOCAL_DEPLOYMENT_PREPARATION.md`,
`reports/L3_0_1D_DEPLOYMENT_DATA_MIGRATION_AUDIT.md`, `.dockerignore`, `.gitignore`.

**Overall: PASS WITH LIMITATIONS.** The L3.0.1D first-deployment runbook is
executable as corrected by §§1–5 below. Four gaps from L3.0.1D are now closed on
paper: (1) local DB hosting is determined (§1), so the initial-dump command is
unambiguous; (2) a path-independent checksum-transfer procedure replaces the broken
`sha256sum -c` re-verification (§2); (3) password exposure is bounded for the
single-operator first slice, with a specified future hardening design (§3);
(4) the scratch-restore drill is explicitly compatible with the guarded script (§4).
§5 supplies the corrected verification SQL, the empty-catalog trap gate, and the
consolidated deployment gate checklist. **No code/script changes are required before
first deployment; §3 hardening is a later, separate phase. Nothing in this audit was
executed against a database, Docker, or any remote host.**

---

## 1. Local DB hosting determination — PASS WITH LIMITATIONS

**Question left open by L3.0.1D §1:** is the current live local database hosted by
the Compose `mysql` service, or by a host-installed/external MySQL? (This decides
whether `scripts/backup_mysql.sh` can produce the initial dump locally.)

**Determination: host-installed/external MySQL (not the Compose service), with high
confidence.** Converging documentary evidence:

- **Defaults point at a host-local server.** `backend/core/config.py:12-16` defaults
  `db_host="localhost"`, `db_port=3306`, `db_name="novelnexus_db"`,
  `db_user="novelnexus_app"` (`db_password` required, no default).
  `backend/core/database.py:10-18` builds the `mysql+pymysql` URL from exactly those
  settings, and `alembic/env.py:22-31` reuses the same settings URL when no explicit
  SQLAlchemy URL is supplied — so the documented host workflow (venv Python +
  `alembic` + Uvicorn) always targets `localhost:3306` unless `.env` overrides it.
- **README local setup creates that server by hand.** `README.md:19` requires
  "MySQL 8.0 or a compatible local MySQL server"; `README.md:42-49` instructs the
  operator to `CREATE DATABASE novelnexus_db …` and
  `CREATE USER 'novelnexus_app'@'localhost'` in a MySQL client. The local-run path
  (§§3–5 of README) then runs `alembic upgrade head` and
  `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`
  (`README.md:77,93`) from the host venv — a host process that can only reach a
  `localhost` MySQL, i.e. a host-installed server.
- **Compose MySQL is deliberately unreachable from the host.** The Compose file is
  explicit: the backend runs against "the isolated Docker MySQL only; the host's
  MySQL is never touched" (`docker-compose.yml:4-5`), with `DB_HOST: mysql`
  (`docker-compose.yml:38`); the `mysql` service publishes **no host port** (no
  `ports:` key, `docker-compose.yml:12-33`). The README Docker section says the same
  (`README.md:422-426`: migrations apply "to the isolated Docker MySQL"; "the host's
  own MySQL … [is] never touched") — phrasing that presupposes a separate host MySQL.
  A host-run backend using the defaults therefore cannot be talking to Compose MySQL.
- **Corroborating workflow fact (L2.2):** the executed migration/import used the
  host venv (`.\.venv\Scripts\alembic.exe upgrade head`), i.e. the
  settings-URL path above, not a container.

**Consequence for the runbook (supersedes L3.0.1D step 8's branch):** on the local
workstation, `scripts/backup_mysql.sh` is the **wrong tool** for the initial dump —
it requires a running Compose `mysql` service plus Docker CLI (absent locally,
L3.0.1C) and bash. The initial dump must be taken with a direct `mysqldump` against
the host MySQL using the script's exact flags
(`--single-transaction --routines --triggers --events`), user `root`/admin if
available (else `novelnexus_app`, whose grants cover `novelnexus_db.*` per
`README.md:48`), piped through `gzip`. `scripts/backup_mysql.sh` remains the correct
tool **on the VM only**, against the Compose MySQL. The VM-side restore path is
unaffected either way.

**Sole residual assumption / operator check (not performed here — `.env` access was
prohibited):** the determination assumes the operator's `.env` does not override
`DB_HOST`/`DB_PORT` away from the `localhost:3306` defaults (e.g. to a previously
published Compose port from before L3.0.1C removed host mappings). Before taking
the dump, the operator should run a **[SAFE]** diagnostic that prints only
host/port/database/user (never the password, never the `.env` file), e.g. a short
Python snippet reading the four non-secret settings, plus confirm a MySQL listener
on 3306 that is independent of `docker compose ps`. If that check contradicts the
determination, fall back to L3.0.1D step 8's Compose branch (`backup_mysql.sh`
against the local Compose service) — the only place the branch still applies.

*Verdict rationale:* PASS WITH LIMITATIONS — determination is strongly evidenced from
code+docs; the one unchecked item (`DB_HOST` override) is by-design unverifiable
under this phase's no-`.env` constraint and is reduced to a single [SAFE] operator
check above.

## 2. Checksum transfer procedure — PASS WITH LIMITATIONS

**Verified mechanism (stronger than L3.0.1D stated).**
`scripts/backup_mysql.sh:57-59` writes the sidecar as
`sha256sum "${OUT}" > "${OUT}.sha256"` where `OUT` is built from
`BACKUP_DIR` (default `./backups`, `:19,35`) — so the sidecar records a
directory-prefixed path such as `./backups/mysqldump-novelnexus_db-<ts>.sql.gz`.
`scripts/restore_mysql.sh:53-58`, when a sidecar exists, does
`cd "$(dirname "${BACKUP_FILE}")" && sha256sum -c "$(basename …).sha256"`.
`sha256sum -c` resolves the filename recorded **inside** the sidecar relative to
that directory — so a script-created sidecar (`./backups/foo.sql.gz`) is looked up
as `<backup-dir>/backups/foo.sql.gz` and **false-refuses even when the file was
never moved**. Transferring to a different VM directory/name breaks it the same way.
Direction is fail-safe (refusal, no corrupt restore), but as written the checksum
gate is unusable for script-created dumps without the procedure below. A second
limitation stands from L3.0.1D: if the `.sha256` file is not transferred,
`restore_mysql.sh:53` silently skips verification (`gzip -t` still runs).

**Reliable transfer procedure (replaces L3.0.1D step 9; no code change needed):**

1. **[SAFE] On the source machine, record the hash *value* (path-independent).**
   From the backup directory, compute and note the 64-hex-digit SHA-256 of the
   `.sql.gz` file itself: `sha256sum mysqldump-novelnexus_db-<ts>.sql.gz`
   (Git Bash) or `Get-FileHash -Algorithm SHA256 <file>` (PowerShell — use only the
   `Hash` value, not the `Path` field). Also run `gzip -t` (container integrity;
   note re-compressing changes the hash, so never re-gzip after hashing). Keep the
   recorded value verbatim; this value — not the sidecar file — is the transfer
   reference.
2. **[OPERATOR] Transfer both files** (`.sql.gz` and its `.sha256`) to the VM
   (e.g. `scp`), preserving the exact dump filename. Renaming is tolerable only
   because step 3 compares values, but preserving the name is strongly preferred.
3. **[SAFE] On the VM, recompute and compare values.** Run the same hash command on
   the transferred file and compare the 64-hex value character-for-character with
   step 1. **Match required before any restore.** A mismatch means stop: re-transfer;
   never "fix" a mismatch by regenerating metadata.
4. **[OPERATOR] Only after the value match, regenerate a VM-local bare-filename
   sidecar.** Preserve the original first (e.g. rename to `<dump>.sql.gz.sha256.orig`),
   then from inside the VM backup directory run
   `sha256sum mysqldump-novelnexus_db-<ts>.sql.gz > mysqldump-novelnexus_db-<ts>.sql.gz.sha256`.
   Because the argument is now a bare filename, the sidecar records only that name,
   and the restore script's `cd`-then-`sha256sum -c` logic (`restore_mysql.sh:54`)
   resolves correctly from any directory. This also repairs the unmoved-file defect
   for VM-created backups thereafter: on the VM, always run backups and restores
   from the backup directory with bare filenames where practical.
5. **[SAFE] Re-run `gzip -t` on the VM copy** as the independent archive check, then
   proceed to the §5 gate G8.

*Verdict rationale:* PASS WITH LIMITATIONS — the procedure makes checksum
verification trustworthy end-to-end with zero code changes; the residual limitations
are procedural (operator must compare values; script still skips the check if a
sidecar is absent, which is why step 3 is a manual gate, not delegated to the script).

## 3. Password-in-argv exposure — PASS WITH LIMITATIONS (design only, not implemented)

**Verified exposure.** Both scripts pass the root password as a client argument:
`backup_mysql.sh:41` (`mysqldump … -p"${MYSQL_ROOT_PASSWORD}"`) and
`restore_mysql.sh:67` (`mysql … -p"${MYSQL_ROOT_PASSWORD}"`). While either runs,
the expanded password is visible in the process list to anyone who can inspect
processes on that host (`ps`/Task Manager command line, `/proc/<pid>/cmdline` on
Linux). The scripts never print/log the value themselves (verified: reads are
env-only at `backup_mysql.sh:21`, `restore_mysql.sh:32`; no echo of the secret;
mysqldump's own warning goes to stderr, outside the archive). A second, operator-side
exposure exists if the password is supplied inline
(`MYSQL_ROOT_PASSWORD=… ./scripts/…`) — that form lands in shell history *and* argv.
The Compose MySQL healthcheck (`docker-compose.yml:23`) expands
`$$MYSQL_ROOT_PASSWORD` **inside** the container, so it is not host-argv-exposed;
residual visibility there is container-local and accepted.

**Risk sizing for slice 1:** on a single-operator VM with no other tenants, the
window is seconds per backup/restore and the audience is effectively the operator
+ root. This is acceptable to proceed under the procedure below; it is **not**
acceptable as the permanent design (any future multi-user/shared host, CI, or
log-shipping of `ps` snapshots would widen exposure).

**Operator procedure for slice 1 (no code change):**

- Prompt silently; never inline, never `source .env` wholesale (that would export
  every secret including `JWT_SECRET_KEY`, broader than needed):
  `read -rsp "MYSQL_ROOT_PASSWORD: " MYSQL_ROOT_PASSWORD; echo; export MYSQL_ROOT_PASSWORD`
  The history records only the variable name. Confirm tracing is off (`set +x` —
  `set -x` would print the expanded `-p` value). `unset MYSQL_ROOT_PASSWORD` when done.
- Accept and note the residual: during the actual dump/restore the value is still
  in host argv (script behaviour) — hence the future fix below, not a blocker now.

**Recommended future design (for a later, separately approved phase — explicitly
NOT implemented in L3.0.1E):** move expansion inside the container, where Compose
already provides `MYSQL_ROOT_PASSWORD` in the `mysql` service environment
(`docker-compose.yml:16`), so the host argv never contains the value:

- Backup: `docker compose exec -T mysql sh -c 'mysqldump --single-transaction
  --routines --triggers --events -uroot -p"$MYSQL_ROOT_PASSWORD" "$DB_NAME"'`
  with the (non-secret) database name passed via `-e DB_NAME=…` and referenced as
  `"$DB_NAME"` container-side. Host argv then contains only the literal
  `$MYSQL_ROOT_PASSWORD`. Keep both `PIPESTATUS` checks unchanged.
- Restore symmetrically: `gunzip -c <file> | docker compose exec -T -e
  DB_NAME=… mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" "$DB_NAME"'`.
- Alternatives considered and ranked below the above: `MYSQL_PWD` (for `-e
  MYSQL_PWD=…` the value still transits the *docker client's* argv, and newer
  clients warn/deprecate `MYSQL_PWD` — verify against the installed client version
  before ever adopting); a mounted `--defaults-extra-file`/login-path inside the
  container (strongest, but adds file-lifecycle complexity disproportionate to
  slice 1). Any adoption must re-run: bash syntax, one VM backup, one §4 scratch
  restore, and a `ps`-during-run check confirming the password is absent from host
  argv.

*Verdict rationale:* PASS WITH LIMITATIONS — exposure is real but small, brief, and
single-operator-bounded; the silent-prompt procedure removes the history/inline
vector today, and a concrete container-side design is specified for later. The
scripts must not be edited in this phase.

## 4. Scratch-restore drill compatibility — PASS WITH LIMITATIONS

**Verified compatibility.** `scripts/restore_mysql.sh` is target-parameterised:
`DB_NAME` is overridable from the environment (`restore_mysql.sh:24`), the
confirmation gate compares against whatever `DB_NAME` is set
(`CONFIRM_RESTORE_DB` must exactly equal it, `:37-41`), and the load targets
`"${DB_NAME}"` (`:67`). Nothing hard-codes `novelnexus_db` as the restore target,
and the script never touches Compose configuration — so a drill against a scratch
database is possible today with **no script change**. Two prerequisites/limits,
both verified from source:

- **The script does not create the target database** (L3.0.1D §1): a plain
  single-database `mysqldump` (no `--databases` flag in `backup_mysql.sh:39-42`)
  emits table DDL/data without `CREATE DATABASE`/`USE`. The scratch DB must be
  created manually first; a missing DB fails loudly (non-zero exit), which is safe.
- **The §2 bare-filename sidecar must already exist on the VM** for the drill to
  exercise the real gate (`restore_mysql.sh:53-58`) — i.e. run the drill *after*
  §2 steps 3–4, so the drill validates the production restore path, not a shortcut.

**Drill procedure (future operator step; not executed here):**

1. With only `mysql` up (`docker compose up -d mysql`, wait healthy), create the
   scratch DB manually (charset/collation matching `README.md:46`):
   `CREATE DATABASE novelnexus_scratch CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`
   via `docker compose exec -T mysql mysql -uroot …` (password per §3).
2. Restore into scratch using **per-command inline variables only** (never
   `export`): `DB_NAME=novelnexus_scratch CONFIRM_RESTORE_DB=novelnexus_scratch
   ./scripts/restore_mysql.sh backups/mysqldump-novelnexus_db-<ts>.sql.gz`.
   **Critical trap:** never `export DB_NAME=novelnexus_scratch` in the shell that
   later runs Compose — `docker-compose.yml:17,40` substitutes `${DB_NAME}` into
   both `MYSQL_DATABASE` and the backend's `DB_NAME`, so an exported scratch value
   would point the backend at the scratch database. Inline prefixes and the
   script's internal assignment do not leak into subsequent Compose commands.
3. Verify the scratch contents with the corrected, database-qualified SQL from §5
   (expect `books=49`, `book_details=46`, `alembic_version=0005_book_details`), and
   run the same `GTID_PURGED`/`DEFINER` inspection as production.
4. Record the drill result (counts + date), then drop the scratch database with a
   separate, explicit operator command (`DROP DATABASE novelnexus_scratch;`).
   Root-via-exec needs no extra grants for the drill; the app user
   (`novelnexus_app`, grants only on `novelnexus_db.*`) cannot read the scratch DB,
   which is a correct additional guard against accidentally serving from it.

*Verdict rationale:* PASS WITH LIMITATIONS — drill is fully supported by the
existing guarded script plus one manual `CREATE DATABASE`; the exported-`DB_NAME`
trap and pre-creation requirement are now documented gates.

## 5. Runbook consistency review (L3.0.1C/D) — PASS WITH LIMITATIONS

**Consistent core (verified):** backup-before-upgrade, stop-app-before-restore,
restore-before-first-backend-start, and healthcheck ordering all agree across
L3.0.1C, L3.0.1D §4, `docker-compose.yml` (`condition: service_healthy` chain;
backend CMD `alembic upgrade head && uvicorn …` at `:62`), and `Caddyfile`
(single upstream `frontend:8501`, `:11-14`; API intentionally unproxied — correct
for the password-auth launch since the frontend reaches `http://backend:8000`
internally, `docker-compose.yml:85`).

**Corrections and precedence rulings (this section supersedes where noted):**

1. **Initial dump command (supersedes L3.0.1D step 8's open branch):** local DB is
   host-installed (§1) — take a direct host `mysqldump` locally; reserve
   `scripts/backup_mysql.sh` for the VM. L3.0.1C's "pre-launch backup if the volume
   is ever pre-populated" (ARM64 step 4) applies to VM-native recurring backups and
   does **not** override restore-before-backend for the transferred dump.
2. **Verification SQL bug in L3.0.1D step 11 (must fix in runbook text):**
   `SELECT COUNT(*) FROM books; SELECT version_num FROM alembic_version;` was run
   via `mysql -uroot -p… -e …` with **no database selected** → `ERROR 1046 (3D000):
   No database selected`. Corrected **[SAFE]** verification (database-qualified;
   also adds the missing `book_details` count):
   `docker compose exec -T mysql mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -e
   "SELECT COUNT(*) AS books FROM novelnexus_db.books;
     SELECT COUNT(*) AS book_details FROM novelnexus_db.book_details;
     SELECT version_num FROM novelnexus_db.alembic_version;"`
   — expected output on the first-deployment dump: `books=49`,
   `book_details=46`, `version_num=0005_book_details`. (For the §4 drill, substitute
   `novelnexus_scratch.*`.) Passing the database as a client argument
   (`mysql … novelnexus_db -e …`) is an equivalent fix.
3. **Checksum re-verification (supersedes L3.0.1D step 9):** use §2's
   value-compare + bare-sidecar regeneration; a bare `sha256sum -c` against the
   transferred original sidecar will false-refuse by design of the recorded path.
4. **Empty-catalog trap (the ordering invariant's reason, now explicit):** if the
   backend starts on a fresh empty `mysql_data` volume before restore, its CMD
   (`docker-compose.yml:62`) runs `alembic upgrade head` on the empty DB, creating
   the full head schema; `alembic_version` reads `0005_book_details`, every
   healthcheck passes, Caddy serves Streamlit — a fully "healthy" deployment with
   **0 books**. Alembic version therefore proves schema, never data. The gate must
   be the §5.2 data counts (`49`/`46`) checked **before** backend startup; and if
   the trap is sprung, the fix is stop backend/frontend/caddy → restore → restart
   (any users registered meanwhile on the empty DB would be overwritten — one more
   reason the restore must precede first public start). Note healthchecks cannot
   detect this state (frontend depends only on backend health).
5. **Minor staleness (non-blocking; future docs fix, out of scope here):** README's
   Docker section still describes three services and host ports 8000/8501
   (`README.md:422,430-431,461-465`) and an `0004` head (`README.md:81,130`),
   superseded by L3.0.1C hardening (four services, Caddy-only publishing) and
   `0005_book_details`. Until the README is refreshed, precedence for deployment is:
   `docker-compose.yml` + L3.0.1C/D reports as corrected here > README Docker section.
   L3.0.1C's phrasing that restore "requires .sha256 check" should be read per
   L3.0.1D/§2 (script-enforced only when a sidecar is present; §2 makes it a manual gate).
   L3.0.1D step 14's "§3 procedure from L3.0.1C" reference is loose — §4 above is the
   operative drill procedure.

**Consolidated final deployment gate checklist** (corrected L3.0.1D §4; stop at any
failed gate — do not proceed):

| Gate | Action | Pass criterion | Type |
|---|---|---|---|
| G1 | VM/DNS/security list provisioned (§L3.0.1B: 22 operator-IP only, 80/443 public, 3306/8000/8501 closed) | Domain resolves to VM | OPERATOR |
| G2 | `docker --version && docker compose version` (Compose v2 required) | Both print versions | SAFE |
| G3 | `docker compose config --quiet` + `--services` (exit codes only; never paste resolved secrets into tickets/logs); `ss -lntp` 80/443 free | Exit 0; services = mysql/backend/frontend/caddy | SAFE |
| G4 | `docker compose build` (ARM64 gate: pyarrow, argon2-cffi, pydantic-core wheels) | Build succeeds, no Rust source-build fallback | OPERATOR |
| G5 | §1 operator check (effective DB host/port/db/user = localhost defaults) + initial dump via direct host `mysqldump` (script's exact flags) `\| gzip`; `gzip -t` | Dump produced; integrity OK | OPERATOR + SAFE |
| G6 | Dump inspection: `gunzip -c … \| grep -iE 'GTID_PURGED\|DEFINER'` | No GTID/DEFINER lines (investigate if found) | SAFE |
| G7 | Record SHA-256 **value** on source (§2 step 1); transfer dump + sidecar | Value recorded verbatim | SAFE + OPERATOR |
| G8 | VM: recompute hash, compare values; then regenerate bare-filename sidecar (§2 steps 3–4); `gzip -t` | 64-hex values identical | SAFE + OPERATOR |
| G9 | `docker compose up -d mysql` only; wait healthy (`docker compose ps`) | mysql healthy; `novelnexus_db` exists; **backend/frontend/caddy still stopped** | OPERATOR + SAFE |
| G10 | §4 scratch-restore drill (manual `CREATE DATABASE`, inline vars, qualified counts, drop scratch) | Scratch books=49, book_details=46, 0005 | OPERATOR |
| G11 | Production restore: silent password prompt (§3), `CONFIRM_RESTORE_DB=novelnexus_db ./scripts/restore_mysql.sh backups/<dump>.sql.gz` | Exit 0; no partial-state error | OPERATOR |
| G12 | **Pre-backend data gate:** corrected qualified SQL (§5.2) | books=49 **and** book_details=46 **and** version=0005_book_details — all three, before backend start | SAFE |
| G13 | `docker compose up -d backend frontend caddy`; `docker compose ps`; `caddy validate` | All healthy; Caddy config valid | OPERATOR + SAFE |
| G14 | `curl -I https://$APP_DOMAIN`; browser smoke (register/login, recommendation search) | HTTPS 200; search returns deterministic mode | SAFE/OPERATOR |
| G15 | VM backup via `scripts/backup_mysql.sh` (bare-filename dir), copy off-instance, record+verify hash (§2) | Verified off-instance copy exists | OPERATOR |

**Remaining blockers are execution-time only** (no code changes): G4 ARM64 build,
G2/G3 first-ever `docker compose config` on the VM, G5–G8 obtaining/transferring the
real dump, G10 drill, G12 data gate, and DNS/ACME at G14.

*Verdict rationale:* PASS WITH LIMITATIONS — L3.0.1C/D are mutually consistent on
ordering and safety; the defects found (unselected-database SQL, sidecar path,
local-tool branch, stale README text) are corrected above without touching code.

---

## Section verdicts

| Section | Verdict |
|---|---|
| 1. Local DB hosting determination | **PASS WITH LIMITATIONS** (host-installed MySQL determined from config/README/Compose evidence; sole residual check is the non-secret effective-host confirmation, §1) |
| 2. Checksum transfer procedure | **PASS WITH LIMITATIONS** (path-independent value-compare + bare-sidecar regeneration specified; script's optional-skip remains a manual gate) |
| 3. Password-in-argv | **PASS WITH LIMITATIONS** (bounded single-operator risk; silent-prompt procedure for slice 1; container-side design specified for a later phase — not implemented) |
| 4. Scratch-restore drill | **PASS WITH LIMITATIONS** (supported today with manual `CREATE DATABASE` + inline `DB_NAME`/`CONFIRM_RESTORE_DB`; exported-`DB_NAME` trap documented) |
| 5. Runbook consistency + gates | **PASS WITH LIMITATIONS** (L3.0.1D SQL fixed, empty-catalog trap gated on data counts, consolidated G1–G15 checklist issued) |
| **Overall** | **PASS WITH LIMITATIONS** — runbook is deployment-ready as a corrected *procedure*; no pre-deployment code changes required; all remaining items are operator execution gates |

## Facts vs assumptions vs recommendations

- **Verified facts** (quoted from source in this session): settings defaults and URL
  construction (`config.py:12-16`, `database.py:10-18`); Compose isolation, internal
  `DB_HOST=mysql`, and backend `alembic upgrade head` CMD (`docker-compose.yml:4-5,38,62`);
  backup/restore flag sets, env-only credential reads, `-p` argv sites, `PIPESTATUS`
  checks, sidecar write/check logic (`backup_mysql.sh:21,39-59`,
  `restore_mysql.sh:32,53-67`); Caddy single-upstream config (`Caddyfile:11-14`);
  README local-DB creation and host-run commands (`README.md:42-49,77,93`).
- **Assumptions** (explicitly unexecuted/uninspected): effective `DB_HOST`/`DB_PORT`
  in the operator's `.env` match the localhost defaults (§1 check); the live DB is at
  `0005_book_details` with 49 books / 46 book_details (per L2.3/L2.7 read-only audits,
  not re-queried here); the eventual dump contains no `GTID_PURGED`/`DEFINER` lines
  (G6 gate); single-operator VM tenancy (§3 sizing).
- **Recommendations** (future phases only; nothing implemented here): §3
  container-side password expansion replacing host `-p` argv; README Docker-section
  refresh (four services, Caddy-only publishing, `0005` head). Neither blocks first
  deployment under the G1–G15 gates.

STOP — L3.0.1E documentation-only audit complete. Sole deliverable is this report;
no scripts/code changed, nothing built, connected, migrated, or deployed.
