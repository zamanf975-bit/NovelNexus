# Phase L3.0.1A — Deployment Preflight (Public Launch at $0)

Date: 2026-12-11 (external plan limits accessed 2026-12-11)
Mode: **preflight only** — no files modified besides this report, no `.env` read,
no accounts/resources created, no deployments, no DB changes, no live/billable API calls.
Baseline: `reports/L3_0_READ_ONLY_ARCHITECTURE_AUDIT.md`.

**Verdict: READY WITH BLOCKERS** — a genuinely-$0 public deployment is feasible
without rewriting the app or migrating the database, via one of two paths in §7.
Blockers are account/capacity/registration items listed in §8, not code problems.
PostgreSQL migration is **not** required.

---

## 1. Minimum deployable application (verified from code)

The smallest existing configuration that runs the full product:

| Piece | Exact existing artifact | Notes |
|---|---|---|
| Backend | `Dockerfile` (python:3.13-slim, core `requirements.txt` only) → `uvicorn backend.main:app` | AI extras (`requirements-ai.txt`: crewai/chromadb/fastembed) are **not** in the image — fine, they stay off |
| Frontend | Same image: `streamlit run frontend/app.py --server.port 8501` (`docker-compose.yml:59`) | Streamlit monolith unchanged; no Next.js needed |
| Database | `mysql:8.0` service + named volume (`docker-compose.yml:7-23`) | Backend container runs `alembic upgrade head` on start (`:47`) |
| Auth | JWT (email/password) + optional Google OAuth (`backend/api/auth.py`) | Google needs env URIs + console registration (§5) |
| Recommendations | Deterministic path = all flags off (`semantic/agentic/live_research/tavily/web_discovery = false`, code defaults `backend/core/config.py` + compose defaults) | 0 LLM calls, 0 embeddings, no Chroma/Ollama/Tavily in this slice |

Health endpoints exist for probes: `/health`, `/health/database` (`backend/main.py`, per L3.0 audit). `.dockerignore` excludes `.env`, `chroma_data`, `models/fastembed`, `logs` from images (verified).

## 2. Database hosting at $0

### 2a. Managed MySQL — one genuine $0 option exists

**Oracle MySQL HeatWave (Always Free standalone DB system)** — externally verified
(Oracle docs, accessed 2026-12-11): every tenancy gets a standalone MySQL HeatWave DB
system in the home region with **50 GB storage for data+logs and 50 GB backup storage**,
indefinitely Always Free. This is a managed, MySQL-compatible database — **zero
application migration**. Caveats to verify at spike time: exact free shape/CPU,
public-endpoint and security-list/network-access options for connections from outside
Oracle Cloud, and regional availability of the free standalone system.
Source: https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm

Everything else managed-MySQL at $0 checked is **not** a permanent free tier:
PlanetScale pricing (accessed 2026-12-11, https://planetscale.com/pricing) has **no
free plan** — cheapest Postgres (non-HA) $5/mo, MySQL-compatible Vitess from $39/mo.
Render offers no MySQL at all. (AWS RDS/Azure/GCP MySQL free offers are time-boxed
trials — not evaluated as permanent $0; treat as non-starters for an ongoing public
service.)

### 2b. Self-hosted MySQL (on a free VM) — practical and simple

Run the existing `mysql:8.0` compose service on a free VM (Oracle A1, §3). Persistence =
attached block volume. This is what the current `docker-compose.yml` already describes;
you also keep full control of backups (volume backups are included in the Oracle free
allowance, below).

### 2c. PostgreSQL alternatives (only relevant if you choose to migrate)

| Option | Free limits (verified 2026-12-11) | Inactivity | Backups | Source |
|---|---|---|---|---|
| **Neon Free** | Permanent free (no card, not a trial): 1 GB storage/project (20 GB acct), 100 CU-hours/project/mo, 5 GB egress/project, 100 projects | **No pause/delete**; compute scales to zero after 5 min, wakes in ~hundreds of ms; limits suspend compute only until next period, data never deleted | No instant restore on Free (6-hour history window); 1 manual snapshot | https://neon.tech/pricing |
| **Supabase Free** | 500 MB DB/project (shared CPU/500 MB RAM), 5 GB egress, max 2 active projects | **Paused after 1 week of inactivity** (manual unpause) | **No automatic backups on Free** | https://supabase.com/pricing |
| **Render Postgres Free** | 1 GB, 1 per workspace | Always-on while unexpired | **Expires 30 days after creation**, +14-day grace, then deleted; no backups, no pooling | https://render.com/docs/free |

### 2d. What a MySQL→PostgreSQL migration would actually cost here (local evidence)

Cheap, because the codebase is ORM-clean: a grep over `backend/` finds **no
MySQL-specific SQL** (no `ON DUPLICATE KEY`, no `AUTO_INCREMENT`, no engine clauses);
the only MySQL ties are `drivername="mysql+pymysql"` + `charset=utf8mb4`
(`backend/core/database.py:11-17`) and the connection URL construction. Alembic
revisions contain no MySQL-specific DDL markers (grep-verified there too); models use
portable types (`JSON`, `Date`, `Text`, server-default `func.now()`).
Required work (estimate): swap driver/URL (+`psycopg` dependency), regenerate/verify a
Postgres baseline migration, dump→transform→load data (49 books + users — trivial
volume), run the 537-test suite against PG. **Estimate: small-to-medium, roughly
1–2 focused days including tests — but unnecessary for launch** given §2a/2b.

## 3. Backend hosting at $0

| Option | Verified free limits (accessed 2026-12-11) | Fit for this backend |
|---|---|---|
| **Oracle Always Free VM** (self-host Docker) | Ampere A1 Flex: **2 OCPU / 12 GB total** (1,500 OCPU-hrs + 9,000 GB-hrs/mo), or 2× AMD micro (1/8 OCPU, 1 GB); **200 GB block volume** incl. boot (min ~47–50 GB), 5 volume backups; 10 TB/mo outbound; **ephemeral-IP→static public IP available in VCN**; card required at signup; $300/30-day trial overlaps but Always Free continues after | **Best fit**: run existing compose verbatim. Risks: A1 "out of host capacity" at signup is documented as common; **idle instances may be reclaimed** if 7-day 95th-percentile CPU <20% **and** network <20% **and** (A1) memory <20% — a quiet public service can trip this; mitigate by sizing 1 OCPU/6 GB (percentages rise), scheduling housekeeping, and IaC/rebuild runbook. Accounts idle 30+ days may be suspended. Sources: oracle.com/cloud/free + docs page above |
| **Google Cloud Run** | Request-based free tier: **180k vCPU-seconds + 360k GiB-seconds + 2M requests/mo** free (instance-based: 240k/450k); scale-to-zero ⇒ cold starts; HTTPS URL built-in; containers supported; **billing account (card) required** — usage past free tier bills, so budget alerts/spending caps are mandatory hygiene; ephemeral filesystem | **Best managed fit** for the backend alone. At 512 MiB/1 vCPU and ~100 ms/req (*estimate*), free tier ≈ >1M requests/mo. Cold start on first request after idle (seconds, *estimate*). No DB included — pair with §2a/2b/2c |
| **Render Free web service** | **0.1 CPU / 512 MB RAM**; spins down after 15 min idle, ~1 min spin-up; **ephemeral filesystem lost on every spin-down/redeploy**; 750 instance-hours/mo per workspace; single instance, no scaling/disks/shell; GitHub deploys; HTTPS included | Works for a demo-grade backend (512 MB is enough for core FastAPI+SQLAlchemy, *estimate*), but 1-minute cold starts + 0.1 CPU make the spike feel broken; **never pair with Render Free Postgres** (30-day expiry trap, §2c). Source: https://render.com/docs/free |
| **Fly.io Free plan** | $1 credit no card; with card: **$5 usage/mo**, ≤3 Machines; smallest always-on 256 MB machine $2.19/mo, 512 MB $3.69/mo; volumes $0.15/GB-mo; Managed Postgres Developer $4/mo | Technically feasible (backend + self-hosted MySQL on a volume, or PG Developer), but the whole stack must squeeze under $5/mo and a card is required — viable fallback only. Source: https://fly.io/docs/about/pricing/ |
| **Hugging Face Spaces** | CPU Basic free hardware = 2 vCPU/16 GB/50 GB **non-persistent** disk, sleeps when idle — **but creating Gradio/Docker Spaces now requires a paid plan** (Free accounts: ≤2 Gradio Spaces on ZeroGPU only); outbound network limited to ports 80/443/8080 (**MySQL 3306 unreachable**) | **Rejected** for backend. Source: https://huggingface.co/docs/hub/en/spaces-overview |
| Vercel / Cloudflare Workers | (not fetched; assessment) | Poor fit without rewrite: function timeouts, no persistent FS, raw-TCP MySQL awkward/absent. Not recommended |

## 4. Frontend hosting at $0

**Streamlit Community Cloud** (verified: free, deploys directly from your GitHub repo
public or private, handles containerization; platform forces `showErrorDetails=false`
and XSRF protection off via its own config; hosted in the US; outbound IPs rotate
without notice) — https://docs.streamlit.io/deploy/streamlit-community-cloud and
…/status (accessed 2026-12-11). Your frontend needs **no rewrite**: it already reads
`NOVELNEXUS_API_URL` (`frontend/config.py:4-7`, default `http://127.0.0.1:8000`) and
must point at the public backend HTTPS URL via Community Cloud secrets/config.
Notes: app processes are recreated on redeploy/reboot, so `st.session_state` logins
reset (users re-login — acceptable for spike; JWT itself is stateless, 30-min expiry
default). Specific sleep/resource quotas were **not** stated on the fetched status
page — treat wake behavior as unverified until the spike measures it. **No Next.js
rewrite is needed or recommended.**

## 5. Security & persistence checklist for launch

- **JWT secret**: set a long random `JWT_SECRET_KEY` in the host's secret store
  (required var, no default — `backend/core/config.py:19`). Rotate = all tokens invalid.
- **Google OAuth** (only if enabled day-1): set `GOOGLE_REDIRECT_URI` to the public
  backend callback (`https://<backend>/auth/google/callback`) and
  `GOOGLE_FRONTEND_REDIRECT_URI` to the public frontend URL (both already env-configurable,
  `config.py:27-33`); register **both exact URIs** in Google Cloud Console. OAuth
  `state` is in-memory (single instance only; logins break across restarts — acceptable
  spike limitation, note it). Launching with password auth only avoids this entirely.
- **CORS**: **not needed** for the Streamlit split — Streamlit runs server-side and the
  browser never calls the backend directly. Add CORS only if a browser-direct client
  is introduced later. (Backend currently has no CORS middleware — verified L3.0.)
- **Rate limiting**: in-memory per-process (20 searches/60s/user). Single small instance
  ⇒ effective; resets on restart; revisit before scaling out.
- **DB credentials/network**: env-only secrets; DB must **not** be public-port exposed —
  on the VM path, MySQL inside the compose network only; on managed paths use SSL +
  network restrictions/allowlist where offered.
- **Logging**: rotating file logs under local `logs/` (`logging_config.py`) assume a
  writable persistent FS. On ephemeral hosts prefer stdout capture; verify the file
  handler cannot fail startup on the chosen platform during the spike.
- **Persistence**: only MySQL data must persist (named volume / managed DB). Chroma,
  model cache, credit ledgers, logs are all expendable in slice 1 (features off).
- **Health checks**: point the platform probe at `/health/database` (checks DB too);
  `/health` alone for liveness.

## 6. Resource feasibility (estimates, clearly labeled)

No RSS/latency measurements were taken in this preflight (read-only constraint);
figures below are **estimates** from dependency profiles, to be confirmed in the spike:

- **Backend (deterministic)**: uvicorn+FastAPI+SQLAlchemy idle ≈120–250 MB RSS; scoring
  49 books is trivial CPU. Comfortable at 512 MB (Render/Cloud Run), happy at 1 CPU.
- **Frontend (Streamlit)**: ≈200–400 MB per app process + smaller per-session overhead.
- **MySQL 8 (compose)**: ≈300–600 MB depending on buffer pool; tune
  `innodb-buffer-pool-size` down on <2 GB hosts.
- **All-in-one VM slice**: ≈1–1.5 GB steady-state → 2 GB floor, 12 GB A1 = abundant headroom.
- **Storage**: images ~1–2 GB total (core-only image), DB data at 49 books ≪1 GB;
  Oracle 200 GB block allowance is plenty.
- **Startup**: container start seconds; MySQL first-init ~10–30 s; `alembic upgrade head`
  fast at this schema size. Cold-start *user-facing* delay: Cloud Run scale-from-zero
  seconds (*estimate*); Render ~1 min (**verified**); Streamlit wake unverified.

## 7. Recommendation (ranked by feasibility)

### Recommended ($0, zero migration, zero code change): Oracle VM + existing compose
```
Browser ──HTTPS──► Oracle A1 VM (home region, static public IP)
                     └─ Caddy/Cloudflare Tunnel (TLS) ─► Streamlit :8501 (frontend svc)
                                                        └► FastAPI :8000 (backend svc)
                                                           └► MySQL 8 :3306 (compose network only, named volume)
```
Exact services: 1× `VM.Standard.A1.Flex` (consider 1 OCPU/6 GB sizing vs idle-reclaim, §3),
existing `docker-compose.yml` unchanged, optional Caddy reverse-proxy (or Cloudflare
Tunnel for hostname TLS + IP hiding). Data flow: user → Streamlit (server-side) →
backend HTTPS → MySQL. All AI flags off.

### Alternative ($0 managed split): Streamlit Cloud + Cloud Run + managed DB
Streamlit Community Cloud frontend → Cloud Run backend (Dockerfile image, min-instances=0,
budget alert set) → **Oracle HeatWave Always Free** MySQL (no migration) *or* self-hosted
MySQL on a tiny free VM. Use **Neon Free Postgres only if** you later choose the §2d
migration (Neon beats Supabase: no weekly pause, no deletion risk; beats Render PG: no
30-day expiry). Key verification item: HeatWave public-endpoint/allowlist mechanics from
Cloud Run's dynamic egress.

Rejected: HF Spaces backend (paid-plan creation gate + port block), PlanetScale ($5+),
Render PG (30-day expiry), Supabase free for primary DB (weekly pause + no backups),
Next.js rewrite (no blocker justifies it).

**Required configuration variables (names only)** — backend: `DB_HOST`, `DB_PORT`,
`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `JWT_SECRET_KEY`, `JWT_ALGORITHM`,
`ACCESS_TOKEN_EXPIRE_MINUTES`, `DEBUG` (+ explicitly-false feature flags:
`SEMANTIC_RECOMMENDATIONS_ENABLED`, `AGENTIC_DISCOVERY_ENABLED`,
`LIVE_RESEARCH_ENABLED`, `TAVILY_ENABLED`); frontend: `NOVELNEXUS_API_URL`;
optional-if-Google-enabled: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`,
`GOOGLE_REDIRECT_URI`, `GOOGLE_FRONTEND_REDIRECT_URI`. (Env-name prefix mapping is
pydantic-settings defaults as used in compose/.env.example — confirm in spike.)

**Migration requirements**: none for the recommended/alternative paths (MySQL stays
MySQL; `alembic upgrade head` at container start handles schema; seed import is a
one-off operator step with dumps, not part of serving).

## 8. Risks, trade-offs, and staged plan

**Risks**: Oracle A1 capacity at signup + idle-reclaim policy (documented, §3);
account suspension after long idleness; Cloud Run post-free-tier billing if alerts are
missed; single-instance state resets (rate limits, OAuth state, sessions); Streamlit
Cloud wake behavior unverified; HeatWave free-shape/network details to confirm.

**Availability trade-offs**: Oracle VM = always-on (best UX) but single point of
failure + reclaim tail-risk. Cloud Run = robust HTTPS/scaling, scale-to-zero cold
starts. Render = worst cold start (~1 min verified). All $0 tiers are best-effort —
no SLA anywhere.

**Staged plan**
1. Create Oracle account; provision A1 (retry regions/ADs for capacity); attach static IP; harden SSH.
2. Deploy compose stack with secrets via env; TLS via Caddy (or tunnel); restrict MySQL to compose network.
3. Point health probes at `/health/database`; smoke: register/login, search (expect `mode=deterministic_fallback`), library/profile flows.
4. (Optional day-1) Google OAuth: register public URIs, set the four env vars, test callback end-to-end.
5. Backups: scheduled `mysqldump`→Object Storage (20 GB Always Free) or volume backups; document restore.
6. Only after stable: evaluate split-managed alternative or Neon/PG migration as a **separate** phase; keep AI flags off until their own decision point.

**Exact sources (accessed 2026-12-11)**: https://www.oracle.com/cloud/free/ ·
https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm ·
https://neon.tech/pricing · https://supabase.com/pricing · https://render.com/docs/free ·
https://cloud.google.com/run/pricing · https://huggingface.co/docs/hub/en/spaces-overview ·
https://docs.streamlit.io/deploy/streamlit-community-cloud ·
https://docs.streamlit.io/deploy/streamlit-community-cloud/status ·
https://planetscale.com/pricing · https://fly.io/docs/about/pricing/

---

## Verdict: READY WITH BLOCKERS

Feasible at $0 today with no rewrite and no database migration. Blockers before/during
the spike: (1) Oracle account + A1 capacity (or Cloud Run billing account + budget
alerts), (2) a public hostname/TLS endpoint, (3) secret provisioning incl. a fresh
`JWT_SECRET_KEY`, (4) Google Console URI registration **iff** Google login launches
day-1. None require code changes. STOP — nothing deployed, implemented, or modified.
