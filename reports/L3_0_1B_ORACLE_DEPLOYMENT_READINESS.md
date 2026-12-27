# Phase L3.0.1B — Oracle A1 Deployment Readiness Audit

Date: 2026-12-11 (Docker Hub architecture data accessed 2026-12-11)
Mode: **READ-ONLY audit.** No files modified/created other than this report, no `.env`
read, no installs/builds/deploys, no DB access, no live API calls, Git untouched.
Target: Ubuntu ARM64, `VM.Standard.A1.Flex`, Docker + Compose, existing stack,
deterministic path only (`SEMANTIC/AGENTIC/LIVE_RESEARCH/TAVILY` all off).

**Overall: PASS WITH LIMITATIONS** — the stack is deployable on A1 after the
pre-deployment edits in §7 (mostly `docker-compose.yml` hardening + a Caddy service +
one ARM64 build verification). No application-code changes are anticipated.

---

## 1. ARM64 compatibility — PASS WITH LIMITATIONS

**Verified facts**

- Base image `python:3.13-slim` (`Dockerfile:4`) publishes a `linux/arm64/v8` variant
  (Docker Hub API, accessed 2026-12-11; ~43 MB compressed). `apt-get install
  build-essential curl` works the same on ARM64 Debian.
- `mysql:8.0` (`docker-compose.yml:8`) publishes `linux/arm64/v8` (Docker Hub API,
  accessed 2026-12-11; ~229 MB compressed). Compose pulls the right arch automatically
  on an A1 VM — no `platform:` pinning needed.
- `PyMySQL` is pure Python (no driver binary to port); SQLAlchemy (C-accelerated but
  with pure-Python fallback), alembic/Mako, httpx, requests, bs4, tldextract are pure.
- Native-extension dependencies enter transitively: `uvicorn[standard]`
  (uvloop, httptools, watchfiles), `pydantic` (pydantic-core, Rust), `pwdlib[argon2]`
  (argon2-cffi, Rust/maturin), `streamlit` → pyarrow, pandas/numpy, Pillow, tornado,
  watchdog, protobuf. Modern releases of all of these ship manylinux aarch64 wheels;
  the resolver (versions are ranges, e.g. `streamlit>=1.40,<2.0`) will select the
  newest compatible set when the image is built **on the VM**.

**Risks / must-verify at first ARM64 build** (estimates of wheel availability, not
measured): `pyarrow` (largest native dep, via Streamlit) and `argon2-cffi` are the two
to confirm first — if a wheel is missing, `argon2-cffi` needs a Rust toolchain that
`build-essential` alone does **not** provide (the `Dockerfile:12-13` comment implying
gcc covers argon2-cffi is therefore optimistic). Fallbacks if the build fails:
pin a version known to ship aarch64 wheels, or add `cargo/rustc` to the build stage.
`pydantic-core`, `uvloop`, `httptools`, `watchfiles`, `numpy/pandas`: wheel coverage is
broad — **LOW** risk. Plain `PyJWT` (no `[crypto]` extra in `requirements.txt:12`) needs
no native crypto — verified pure-Python path for HS256.

*Inference*: the Windows/x86_64 dev environment proving Python 3.13 compatibility says
nothing about ARM wheels — hence the build-on-VM gate in §7 rather than an assumption.

## 2. Docker Compose production readiness — PASS WITH LIMITATIONS

**Already production-sound (verified in `docker-compose.yml`)**

- MySQL has a real healthcheck (`mysqladmin ping`, :17-22) and backend waits with
  `condition: service_healthy` (:50-52) — no startup race.
- Frontend already talks to the backend over compose DNS:
  `NOVELNEXUS_API_URL: http://backend:8000` (:58) — the deterministic slice needs **no
  public backend URL at all**.
- `restart: unless-stopped` on all three services; required secrets fail fast via
  `${VAR:?}` substitution (:11,14,32-33); DB name/user have sane defaults; feature
  flags default `false` (:39,42,44) matching the deterministic-only requirement.
- Backend start command runs `alembic upgrade head && uvicorn …` (:47) against the
  *isolated compose MySQL only* (file header :2-4).

**Gaps to fix in the implementation phase (exact edits, §7)**

1. **Backend port 8000 is published to the host** (:48-49) — on a public VM this exposes
   the API directly, bypassing any TLS/proxy. Unpublish it (compose-network only) or bind
   `127.0.0.1:8000` if host debugging is needed. (Google OAuth, if enabled later, routes
   through Caddy instead — §5.)
2. **Frontend port 8501 published** (:60-61) — should sit behind Caddy; either unpublish
   and put Caddy on the compose network, or bind localhost.
3. **No resource limits** anywhere (no `mem_limit`/`deploy.resources`) — one runaway
   container can starve MySQL on a 12 GB VM. Add per-service limits (§6).
4. **No backend/frontend healthchecks** (MySQL's exists). `curl` is already in the image
   "for the backend healthcheck" (`Dockerfile:12-13`) but no HEALTHCHECK/compose
   healthcheck uses it yet. Add `GET /health/database` for backend; Streamlit exposes
   `/_stcore/health`.
5. Non-reproducible builds: all deps are ranges; builds on the VM will float to latest
   compatible — acceptable for spike, pin later.

## 3. MySQL persistence and recovery — PASS WITH LIMITATIONS

**Verified facts**

- Persistence is a named volume `mysql_data:/var/lib/mysql` (:15-16, :66-67) on the VM's
  boot block volume (part of the 200 GB Always Free allowance) — survives container
  recreation and stack restarts; **not** replicated (single point of failure accepted
  for $0 tier; mitigated by backups below).
- `MYSQL_DATABASE/USER/PASSWORD` env vars only take effect on **first initialization**
  of an empty volume — later edits do not rotate DB users. Root/app passwords must be
  set correctly at first boot or the volume wiped deliberately.
- Migrations run on every backend start via `alembic upgrade head` (:47): at head it's a
  no-op (safe under `restart: unless-stopped` crash loops). **Caveat (database fact):**
  MySQL DDL auto-commits statement-by-statement, so a *failed* mid-migration upgrade can
  leave partially-applied schema while `alembic_version` lags — application code failure
  alone (crash loop, bad env) cannot damage rows, but a failed *schema* upgrade can
  drift the schema. Hence the mandatory pre-upgrade backup in the plan below.

**Safe backup/restore plan (designed, NOT executed)**

- *Before first deploy and before every `alembic upgrade`/image change*:
  `docker compose exec mysql mysqldump -uroot -p… novelnexus_db > backup-<ts>.sql`
  (or OCI boot-volume backup — 5 included free — which captures the named volume with
  the instance filesystem).
- *Nightly after launch*: scheduled mysqldump retained locally + copied off-instance
  (Object Storage Always Free 20 GB, or `scp` to operator machine).
- *Restore*: stop `frontend`/`backend` → restore dump into the (possibly fresh) volume
  (`docker compose exec -T mysql mysql -uroot -p… db < backup.sql`) **or** restore the
  boot-volume backup and reboot → `docker compose up -d` (alembic runs at head) →
  verify `/health/database` + login/search smoke.
- *Point-in-time recovery beyond the last dump is not available* on this path; recovery point = last dump
  (documented limitation, acceptable at spike scale).

## 4. Security — PASS WITH LIMITATIONS

- **MySQL isolation: good** — no host port published; reachable only on the compose
  network (:7-23). On the VM, also keep OCI security list closed for 3306.
- **JWT**: `JWT_SECRET_KEY` is a required setting with no default (`config.py:19`) —
  the app fails fast without it; compose enforces it too (`${…:?}`, :33). Generate a
  fresh secret on the VM (host `.env`, mode 600), never committed. `Settings` also reads
  a `.env` file (`config.py:127`) — `.dockerignore` excludes `.env` from images (verified
  in L3.0.1A), and compose injects values explicitly.
- **`DEBUG` hazard**: code default is `True` (`config.py:9`) with a label parser mapping
  `release/production/prod → False` (`config.py:114-124`). Compose defaults
  `DEBUG=${DEBUG:-release}` (:36) → False in the compose path ✓, but anything running
  outside compose without env would boot in debug — the deploy runbook must set it
  explicitly. *Verified behavior, both halves.*
- **Published ports today**: 8000 + 8501 to the host (§2) — the main exposure to close.
  OCI side (implementation phase): security list allows 22 only from operator IP (key
  auth, password auth off), 80/443 public for the proxy, everything else closed.
- **Google OAuth is optional**: password routes (`POST /auth/login`, register —
  `backend/api/auth.py:38,59`) are independent of the Google routes (`:81,133,160,200`).
  Launch can be password-only; enable Google later by adding env vars + console URIs.
- **Frontend sessions**: in-memory per-process token store (`auth_store.py:21-30`,
  docstring :10-11) — Streamlit restart ⇒ re-login. Fine for spike; note it in user comms.
- Streamlit's own XSRF protection stays on for self-hosted deployments (the off setting
  seen in L3.0 was a Community Cloud platform override) — keep it on behind Caddy.

## 5. HTTPS and routing — PASS WITH LIMITATIONS

**Recommendation: Caddy on the same VM** (new `Caddyfile` + compose service in the
implementation phase), single public hostname, e.g.:

```
app.example.com {
    reverse_proxy frontend:8501
    # only if Google OAuth is enabled later:
    handle_path /auth/* { reverse_proxy backend:8000 }
    handle_path /api/*  { reverse_proxy backend:8000 }
}
```

Why Caddy over Cloudflare Tunnel for slice 1: automatic Let's Encrypt for a domain you
point at the VM's static IP; no third-party daemon/token to manage; Streamlit's
WebSocket upgrade is proxied transparently; the frontend→backend hop stays on compose
DNS (`http://backend:8000`, already wired) so the backend needs **no public port** for
password-auth launch. Cloudflare Tunnel remains a fine alternative if you cannot open
80/443 or want to hide the VM IP — it costs an extra always-on connector and account
dependency, so it is the fallback, not the default.

Requirements: a domain (free subdomain works), DNS A record → VM static public IP,
OCI security list 80/443 open. SSH stays key-only on 22.

## 6. Resource sizing — PASS WITH LIMITATIONS (all figures below are estimates unless marked verified)

- **VM**: `VM.Standard.A1.Flex` **2 OCPU / 12 GB** recommended (the full Always Free
  allowance; headroom for build-time spikes — the ARM64 `pip install` + source builds
  are the hungriest moment). 1 OCPU/6 GB also fits the runtime slice and raises
  memory-utilization % (relevant to Oracle idle-reclaim thresholds from L3.0.1A) at the
  cost of build headroom. Decide at provisioning; resizing later is possible.
- **Container budgets to set** (implementation phase): mysql 2 GB, backend 768 MB–1 GB,
  frontend 1.5 GB, caddy 256 MB — total ≈5 GB ceiling on a 12 GB VM (est. steady-state
  actuals: MySQL ~0.3–0.6 GB, backend ~0.15–0.3 GB, Streamlit ~0.2–0.4 GB).
- **Images**: base layers verified from Docker Hub (python arm64 ~43 MB compressed,
  mysql arm64 ~229 MB compressed); built app image **estimate** 0.6–1 GB (build-essential
  is retained in the final image — `Dockerfile:14-16` removes apt lists only), shared by
  both app services (single build). Disk: 200 GB block volume — ample.
- **Startup/health**: MySQL first-init tens of seconds; backend waits for healthy
  (verified config); Streamlit first-page load after start is seconds-scale (estimate).
  Add the §2 healthchecks so `docker compose ps` post-deploy verification is one command.

## 7. Readiness verdict, blockers, and implementation-phase changes

### Per-area verdicts

| Area | Verdict |
|---|---|
| 1. ARM64 compatibility | **PASS WITH LIMITATIONS** (images verified; pyarrow/argon2 wheel check at first build) |
| 2. Compose production readiness | **PASS WITH LIMITATIONS** (healthcheck ordering + internal DNS already right; ports/limits/TLS to add) |
| 3. MySQL persistence & recovery | **PASS WITH LIMITATIONS** (volume + fail-safe startup; backup automation + restore drill still to create) |
| 4. Security | **PASS WITH LIMITATIONS** (MySQL unpublished, fail-fast secrets, password-auth independence; close published ports, pin DEBUG) |
| 5. HTTPS & routing | **PASS WITH LIMITATIONS** (internal DNS works today; Caddy design ready, not yet implemented) |
| 6. Resource sizing | **PASS WITH LIMITATIONS** (A1 2/12 ample on estimates; limits to set in compose) |

### Exact blockers before deployment

1. **ARM64 build gate**: first `docker compose build` on the VM must succeed — watch
   `pyarrow`, `argon2-cffi`, `pydantic-core` wheels (§1 fallbacks ready).
2. **Domain + DNS + OCI security list** (80/443 in, 22 key-only from operator IP).
3. **Production `.env` on the VM** (600 perms): fresh `JWT_SECRET_KEY`, DB passwords,
   explicit `DEBUG=release`. Values never enter the repo.
4. **Compose hardening edits** (implementation phase, below) — ports unpublish/bind,
   limits, healthchecks, Caddy service.
5. **Backup automation + one restore drill** before the first `alembic upgrade` against
   populated data (§3).

### Files that would change in a later implementation phase (exact list)

- `docker-compose.yml` — unpublish/bind `8000` & `8501`, add resource limits + backend/frontend healthchecks, add `caddy` service.
- `Caddyfile` (**new**) — reverse-proxy + TLS config (§5).
- `Dockerfile` — only if the ARM64 build gate fails (Rust toolchain or dep pins); possibly strip `build-essential` in a multi-stage build (size, optional).
- `scripts/backup.sh` / restore runbook (**new**, can live outside repo on the VM) — §3 procedure.
- Server-side `.env` on the VM (**not** a repo file) — secrets/flags.
- No application code (`backend/`, `frontend/`) changes anticipated.

### Safe deployment sequence (implementation phase, for later execution)

1. Provision A1 (2 OCPU/12 GB, Ubuntu 22.04/24.04 ARM64), static public IP, security list per §4; SSH key-only.
2. Install Docker Engine + Compose plugin; clone repo at the tested commit; place production `.env` (600).
3. `docker compose build` — **ARM64 gate** (§1). Fix/verify wheels before proceeding.
4. `docker compose up -d mysql`; wait healthy; first-boot DB init with the env passwords.
5. `docker compose up -d backend` (runs `alembic upgrade head`); verify `/health/database` via `docker compose exec`.
6. Take **pre-launch mysqldump + boot-volume backup** (§3).
7. Add Caddy (DNS already pointing at VM) → `docker compose up -d frontend caddy`; verify HTTPS + login + search smoke (`mode=deterministic_fallback`).
8. Enable nightly backup cron; document restore; only then consider public announcement / Google OAuth.

### Rollback / recovery sequence

- *Bad deploy, code/config only*: `docker compose down` → fix/revert config or image →
  `up -d` (MySQL volume untouched; migrations at head are no-ops).
- *Failed migration*: stop backend/frontend → restore pre-upgrade mysqldump (§3) →
  `alembic upgrade head` with the corrected revision set → health + smoke checks.
- *Data corruption / VM loss*: provision replacement VM → restore boot-volume backup
  (fastest) or fresh compose + mysqldump restore → DNS cutover → verify.
- *Oracle reclaim/idle event*: reprovision from latest dump/volume backup per the same
  path; post-incident, re-evaluate sizing (§6).

---
*Facts vs estimates*: §1 image architectures, §2–§4 code/compose/config behavior are
verified from the repo and Docker Hub (2026-12-11). Wheel-availability likelihoods,
memory figures, and startup timings are estimates pending the §7 build gate and spike
measurements. Nothing was implemented, built, deployed, or modified by this audit.
