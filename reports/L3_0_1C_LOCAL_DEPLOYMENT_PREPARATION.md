# Phase L3.0.1C — Local Deployment Preparation Report

Date: 2026-12-11
Scope: local repository preparation only for Oracle A1 (Ubuntu ARM64, Docker Compose,
FastAPI + Streamlit + MySQL 8 + Caddy HTTPS, deterministic mode). **Nothing was
deployed, built, migrated, or connected to any remote host.**

## Files changed / created

| File | Action | Why |
|---|---|---|
| `docker-compose.yml` | **Modified** | Phase 2 hardening + Phase 3 Caddy service (details below) |
| `Caddyfile` | **Created** | Phase 3 edge proxy config (single upstream: Streamlit) |
| `scripts/backup_mysql.sh` | **Created** | Phase 4 safe timestamped backup (env credentials, integrity-verified) |
| `scripts/restore_mysql.sh` | **Created** | Phase 4 gated destructive restore (explicit operator confirmation required) |
| `reports/L3_0_1C_LOCAL_DEPLOYMENT_PREPARATION.md` | **Created** | This report (Phase 5) |

No application code (`backend/`, `frontend/`, `database/`, `alembic/`) was modified.
`Dockerfile` needed no change (base image already multi-arch; `curl` already present
for healthchecks). No pre-existing backup scripts existed (`scripts/` held only
`create_tables.py`, `import_seed_catalog.py`, `live_royalroad_smoke.py`).

## Compose service architecture (after hardening)

```
Internet ──80/443──► caddy ──reverse_proxy──► frontend (Streamlit :8501)
                        (only public svc)         │  NOVELNEXUS_API_URL=http://backend:8000
                                                  ▼
                                              backend (FastAPI :8000, internal only)
                                                  │  DB_HOST=mysql:3306
                                                  ▼
                                              mysql (:3306, internal only, mysql_data volume)
```

- **Public vs internal ports**: only `caddy` publishes host ports (`80:80`, `443:443`,
  `443:443/udp` for HTTP/3). `backend` 8000 and `frontend` 8501 host mappings were
  **removed**; `mysql` never publishes. Verified by YAML structural assertions (§Validation).
- **Startup ordering preserved/upgraded**: mysql healthcheck (pre-existing) → backend
  `condition: service_healthy` → frontend now also `service_healthy` on backend →
  caddy depends on frontend. Backend still runs `alembic upgrade head && uvicorn …`.
- **Healthchecks**: mysql `mysqladmin ping` (pre-existing); backend
  `curl -fsS http://127.0.0.1:8000/health` (new; `backend/main.py:52`); frontend
  `curl -fsS http://127.0.0.1:8501/_stcore/health` (new, Streamlit's built-in endpoint).
  15s interval / 5s timeout / 5 retries / 40s start period (app services) — the start
  period absorbs the `alembic upgrade head` step.
- **Resource limits** (`deploy.resources.limits`): mysql 2G/1.0 CPU, backend 1G/1.0,
  frontend 2G/1.0, caddy 256M/0.5 — ceilings sized for a 2–12 GB A1 VM; tune to the
  provisioned shape.
- **Persistent volumes**: `mysql_data` (unchanged), plus new `caddy_data` (`/data` —
  certificates/ACME state; **back this up or certs re-issue**) and `caddy_config`
  (`/config`). `restart: unless-stopped` preserved on every service.
- **AI features**: all remain default-off; defaults are now explicit in compose for
  `LIVE_RESEARCH_ENABLED`, `LIVE_RESEARCH_LLM_ENABLED`, `TAVILY_ENABLED`,
  `WEB_DISCOVERY_ENABLED` (in addition to pre-existing agentic/semantic/royalroad flags).

## Caddy hostname configuration

`Caddyfile` uses Caddy's env placeholder: `{$APP_DOMAIN:localhost}`. Compose passes
`APP_DOMAIN: ${APP_DOMAIN:-localhost}`. Locally (or pre-DNS) it defaults to `localhost`
with Caddy's internal CA; on the VM set `APP_DOMAIN=your.domain` in the server-side
`.env` with DNS A → VM static IP, and Caddy provisions/renews Let's Encrypt HTTPS
automatically. No real domain is committed anywhere. No FastAPI/OAuth routes are
proxied in this password-auth launch (callback paths intentionally not added —
verified Google routes exist at `backend/api/auth.py:133,160,200` for a future phase).

## Backup / restore

- **Backup** (`scripts/backup_mysql.sh`): requires `MYSQL_ROOT_PASSWORD` in the
  environment (never hard-coded/printed); refuses to run if the `mysql` Compose service
  isn't running; writes `backups/mysqldump-<DB>-<YYYYMMDD-HHMMSS>.sql.gz` via
  `mysqldump --single-transaction` through `docker compose exec`, checks both pipeline
  exit codes, `gzip -t` verification, and a `.sha256` sidecar. **A backup must be
  verified before any destructive restore** — the script prints "verified" only after
  the integrity check passes. Take one before every `alembic upgrade`/deploy.
- **Restore** (`scripts/restore_mysql.sh`, destructive, explicit operator action only):
  requires (1) existing backup file passing `gzip -t` and `.sha256` check, (2)
  `CONFIRM_RESTORE_DB` env exactly equal to the target `DB_NAME`, (3)
  `MYSQL_ROOT_PASSWORD` in env. Documented procedure: fresh backup first → stop
  backend/frontend/caddy → run restore → `docker compose up -d` → verify
  `/health/database` + login/search smoke. **Neither script was executed in this phase**
  (syntax-checked only, §Validation).

## Server-side environment variables (names only — no values)

Backend/Compose: `MYSQL_ROOT_PASSWORD`, `DB_PASSWORD`, `DB_NAME`, `DB_USER`, `DB_HOST`
(set internally to `mysql`), `DB_PORT`, `JWT_SECRET_KEY`, `JWT_ALGORITHM`,
`ACCESS_TOKEN_EXPIRE_MINUTES`, `DEBUG` (must be `release`/`production` — code default
is debug-on outside Compose), `APP_DOMAIN` (Caddy hostname). Feature flags (keep
`false`): `AGENTIC_DISCOVERY_ENABLED`, `SEMANTIC_RECOMMENDATIONS_ENABLED`,
`LIVE_RESEARCH_ENABLED`, `LIVE_RESEARCH_LLM_ENABLED`, `TAVILY_ENABLED`,
`WEB_DISCOVERY_ENABLED`, `ROYALROAD_EVIDENCE_ENABLED`. Frontend:
`NOVELNEXUS_API_URL` (already `http://backend:8000` in compose). Optional later:
`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`,
`GOOGLE_FRONTEND_REDIRECT_URI`.

## ARM64 build verification steps (first VM session)

1. `docker compose build` on the VM (native ARM64 build; allow several minutes).
2. Watch specifically: `pyarrow` (Streamlit), `argon2-cffi` (pwdlib[argon2]),
   `pydantic-core`, `uvloop`/`httptools`/`watchfiles` (uvicorn[standard]) wheel
   installation lines — any source-build fallback for the Rust crates needs cargo
   (not in the image); fix by pinning wheel-available versions or adding a Rust
   build tool in that event (separate change, re-audit).
3. `docker compose up -d mysql` → wait `healthy`; `up -d backend` → check
   `docker compose ps` health + `curl localhost:8000/health` from inside the network
   (`docker compose exec backend curl -s localhost:8000/health/database`).
4. Take a pre-launch backup (§Backup) **before** first `alembic upgrade` if the volume
   is ever pre-populated; on a fresh volume the first init + migrations run cleanly.
5. `up -d frontend caddy`; verify `https://$APP_DOMAIN` loads Streamlit, login works,
   and a search returns `mode=deterministic_fallback`.

## Rollback procedure

- *Config/code deploy gone wrong*: `docker compose down` → correct the server-side
  `.env`/files → `docker compose up -d` (MySQL volume untouched; migrations at head
  are no-ops).
- *Failed migration*: stop backend/frontend/caddy → restore the pre-upgrade dump with
  `scripts/restore_mysql.sh` (§Backup gates) → `docker compose up -d` → verify
  `/health/database`.
- *Full loss*: provision replacement VM → fresh clone + `.env` → restore latest dump
  (or OCI boot-volume backup) → repoint DNS → smoke check.

## Validation results (Phase 6)

| Check | Result |
|---|---|
| YAML parse + structural assertions (PyYAML) | **PASS** — services {mysql, backend, frontend, caddy}; `ports: None` for mysql/backend/frontend; caddy `80/443/443udp`; healthchecks present ×3; limits 2G/1G/2G/256M; all 7 AI flags default `false` via `${VAR:-false}`; `NOVELNEXUS_API_URL=http://backend:8000`; volumes {mysql_data, caddy_data, caddy_config}; frontend depends_on backend `service_healthy` |
| `docker compose config` | **SKIPPED — Docker CLI not installed on this workstation** (`docker` not recognized). YAML structural validation substituted; re-run `docker compose config` as the first VM step before `up` |
| Bash syntax (`bash -n` via Git Bash) | **PASS** — both scripts exit 0 |
| Python tests (deployment-relevant: `tests/test_migrations.py`, `tests/test_l2_seed_import.py`) | **23 passed** |
| `git diff --check` | **PASS** (exit 0) |
| Secret scan (changed files) | **PASS** — only env-var *names*/references; no literal credentials, keys, or PEM blocks introduced |
| AI accidentally enabled | **No** — defaults asserted `false` above; no flags flipped |
| MySQL publicly exposed | **No** — no `ports:` on mysql service (verified) |
| Containers started / images built / migrations run | **None** (prohibited; none attempted) |

## Known limitations

- `docker compose config` could not be executed locally (no Docker CLI here) — first
  VM step must run it; YAML structure was machine-verified instead.
- ARM64 wheel availability (pyarrow/argon2-cffi) remains **unverified until the first
  VM build** (L3.0.1B gate) — this workstation is Windows/x86_64.
- `deploy.resources.limits` are ceilings honored by Compose v2; they don't reserve RAM.
- Backup scripts read credentials from the *shell environment* — the operator must
  export `MYSQL_ROOT_PASSWORD` (e.g. sourced from the server-side `.env` with care)
  on the VM; scripts never read `.env` files themselves.
- File-based app logging (`logs/`) inside containers is ephemeral — acceptable for the
  spike; stdout capture is a later-phase improvement.
- Caddy `caddy_data` holds ACME account/certs — include it (or the whole boot volume)
  in VM backups to avoid rate-limit churn on rebuilds.

## Phase verdicts

| Phase | Verdict |
|---|---|
| 1. Reinspect | **PASS** (findings reconfirmed; no pre-existing backup scripts) |
| 2. Compose hardening | **PASS** |
| 3. Caddy proxy | **PASS** |
| 4. Backup/restore | **PASS** (scripts created + syntax-validated; deliberately not executed) |
| 5. Documentation | **PASS** (this report) |
| 6. Validation | **PASS WITH LIMITATION** (`docker compose config` unavailable locally — no Docker CLI; YAML + structural + test validation substituted) |

## Completion confirmations

1. Per-phase verdicts: see table above.
2. Files changed/created: `docker-compose.yml` (modified), `Caddyfile` (new),
   `scripts/backup_mysql.sh` (new), `scripts/restore_mysql.sh` (new), this report (new).
3. Tests/validation: YAML structural PASS; bash syntax PASS; 23 pytest passed;
   `git diff --check` PASS; secret scan PASS.
4. **Existing database untouched** — no DB connections, migrations, or imports performed.
5. **User `.env` untouched** — never read, modified, or printed (Compose substitution
   was not executed locally since Docker CLI is absent).
6. **Uncommitted work preserved** — edits were surgical (`edit` tool on compose only)
   plus five new files; no reset/stash/checkout/discard performed.
7. Remaining blockers (deployment-time, unchanged from L3.0.1B): provision A1 VM +
   static IP + domain/DNS + OCI security list; first ARM64 build gate; production
   server-side `.env` provisioning; `docker compose config` sanity run on the VM;
   backup-cron + restore drill before relying on recovery.

STOP — local preparation complete. Nothing deployed, provisioned, built, or committed.
