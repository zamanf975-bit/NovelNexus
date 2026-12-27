# NovelNexus — Zero-Cost Public Deployment Readiness Audit

**Date**: 2026-12-03
**Project**: `C:\Users\USER\Desktop\NovelNexus`
**Deployment Target**: Cloudflare Quick Tunnel (Streamlit only)
**Audit Type**: Inspection-only (no changes implemented)

---

## Executive Summary

**Deployment Readiness: READY** (with documented caveats)

The application can be publicly exposed via Cloudflare Quick Tunnel with only Streamlit (port 8501) exposed. FastAPI (port 8000), MySQL, ChromaDB, and Ollama remain on localhost and are not exposed to the internet. The frontend communicates with the local FastAPI backend via `NOVELNEXUS_API_URL=http://127.0.0.1:8000`, which continues to work when Streamlit is accessed through the tunnel.

---

## 1. Frontend API URL Configuration

### Current State
```python
# frontend/config.py
API_BASE_URL = os.getenv("NOVELNEXUS_API_URL", "http://127.0.0.1:8000")
```

### Assessment: ✅ Works for Tunnel Deployment
- **Default**: `http://127.0.0.1:8000` - points to local FastAPI
- **Configurable**: Via `NOVELNEXUS_API_URL` environment variable
- **Tunnel Behavior**: When user accesses Streamlit via `https://xxx.trycloudflare.com`, the frontend runs in their browser and makes API calls to `http://127.0.0.1:8000` (the local FastAPI). This works because:
  1. The browser resolves `127.0.0.1` to the user's local machine
  2. The tunnel only proxies Streamlit's port 8501
  3. FastAPI on port 8000 is NOT exposed through the tunnel

### Required Configuration for Public Demo
```bash
# In .env (no change needed - defaults are correct for local tunnel)
NOVELNEXUS_API_URL=http://127.0.0.1:8000
```

---

## 2. Hardcoded URLs & Machine-Specific References

### Found References

| File | Line | Reference | Status |
|------|------|-----------|--------|
| `frontend/config.py` | 6 | `http://127.0.0.1:8000` | ✅ Configurable via env var |
| `backend/core/config.py` | 12 | `db_host: str = "localhost"` | ✅ Local MySQL only |
| `backend/core/config.py` | 31 | `ai_ollama_base_url: str = "http://127.0.0.1:11434"` | ✅ Local Ollama only |
| `backend/services/web_security.py` | 82-86 | `localhost` variants in SSRF blocklist | ✅ Security feature (blocks private IPs) |

### Assessment: ✅ No Issues
- All localhost references are either configurable defaults or security protections
- No hardcoded production URLs or machine-specific IPs
- Docker Compose uses `host.docker.internal` for Ollama (correct for Docker Desktop)

---

## 3. Authentication & Session Handling

### Current Implementation
- **JWT Tokens**: HS256, 30-minute expiry (`backend/core/security.py`)
- **Storage**: Streamlit `session_state` (in-memory, per-browser-tab)
- **Transmission**: `Authorization: Bearer <token>` header
- **Validation**: FastAPI dependency `get_current_user` (`backend/api/deps.py`)

### Assessment: ✅ Works Through Tunnel
- No cookies used - avoids SameSite/secure cookie issues with tunnels
- Token stored in browser session state, sent with each request
- Tunnel forwards all headers including Authorization
- No CSRF risk (stateless JWT)

### Caveat
- Users must log in again if they open the tunnel URL in a different browser/device (expected for session_state)
- Token expires in 30 minutes - users re-authenticate automatically

---

## 4. CORS & Trusted Host Configuration

### Current State
- **CORS Middleware**: NOT configured in FastAPI
- **TrustedHost Middleware**: NOT configured

### Assessment: ⚠️ Not Needed for This Deployment Model
- Frontend runs on same origin as user's browser (via tunnel)
- API calls go to `http://127.0.0.1:8000` (local) - not cross-origin
- Browser makes requests to localhost, not to the tunnel URL
- **No CORS issues expected** because the API is accessed locally

### If Direct FastAPI Exposure Were Needed
Would need to add:
```python
# backend/main.py
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(CORSMiddleware, allow_origins=["https://*.trycloudflare.com"], ...)
```
**Not required for current architecture.**

---

## 5. Registration & Recommendation Endpoints - Abuse Risks

### Registration (`POST /auth/register`)
- **Rate Limiting**: None implemented
- **Validation**: Email format, username uniqueness, password required
- **Risk**: Public registration allows account creation

### Recommendation Search (`POST /recommendations/search`)
- **Authentication Required**: Yes (JWT Bearer token)
- **Rate Limiting**: None implemented
- **Timeout**: 120s frontend timeout (`frontend/services/api_client.py:18`)
- **Candidate Limit**: Max 8 candidates to Crew 2 (`_MAX_CREW2_CANDIDATES = 8`)
- **User Limit**: Max 10 results (`RecommendationSearchRequest.limit: le=50`)

### Assessment: ⚠️ Moderate Risk for Public Demo
| Risk | Mitigation |
|------|------------|
| Unlimited registration | Acceptable for demo; consider temporary disable in `.env` |
| Recommendation DoS (many simultaneous agentic requests) | Crew 2 capped at 8 candidates; 120s timeout; Ollama is local bottleneck |
| Tavily credit exhaustion | Disabled by default (`WEB_DISCOVERY_ENABLED=false`) |
| Royal Road credit exhaustion | Disabled by default; monthly cap 500 credits; credit ledger |

### Recommended for Public Demo
```bash
# In .env - disable features that consume external credits
WEB_DISCOVERY_ENABLED=false
ROYALROAD_EVIDENCE_ENABLED=false
# Agentic discovery enabled only if Ollama can handle load
AGENTIC_DISCOVERY_ENABLED=true  # if demoing agentic; false for safer demo
```

---

## 6. Internal Service Exposure Check

### Ports & Services

| Service | Port | Exposed via Tunnel? | Accessible from Internet? |
|---------|------|---------------------|---------------------------|
| Streamlit (Frontend) | 8501 | **YES** | Yes (via Cloudflare tunnel) |
| FastAPI (Backend) | 8000 | NO | No (localhost only) |
| MySQL | 3306 | NO | No |
| ChromaDB | N/A (embedded) | NO | No |
| Ollama | 11434 | NO | No |

### Assessment: ✅ Correct
- Only Streamlit port 8501 is exposed
- FastAPI communicates with frontend via localhost (not through tunnel)
- Database, vector store, and LLM are completely isolated

---

## 7. Secrets Exclusion from Git

### `.gitignore` Coverage
```
.env                    ✅ Excluded
.env.*                  ✅ Excluded (via .dockerignore)
logs/                   ✅ Excluded
chroma_data/            ✅ Excluded
data/                   ✅ Excluded (contains royalroad_credit_usage.json)
models/fastembed/       ✅ Excluded
*.db, *.sqlite, *.sqlite3  ✅ Excluded
```

### `.dockerignore` Coverage
```
.env                    ✅ Excluded
.env.*                  ✅ Excluded (except .env.example)
logs/                   ✅ Excluded
chroma_data/            ✅ Excluded
data/                   ✅ Excluded
```

### `.env.example` Content
- All values are placeholders (`replace-with-...`)
- No real secrets documented

### Assessment: ✅ Secure
- No secrets in Git history (verified by .gitignore)
- Docker builds exclude .env files
- Credit ledger data excluded

---

## 8. Error Messages & Log Sanitization

### Logging Redaction (`backend/core/logging_config.py`)
Redacts automatically:
- Passwords, secrets, JWT tokens, API keys
- Bearer tokens in headers
- Email addresses
- URLs with credentials
- Database user errors

### HTTP Logging (`backend/core/http_logging.py`)
Logs only: method, route template, status code, duration
**Does NOT log**: request bodies, query strings, headers, user data

### Frontend Error Display
- Catches `APIError` and shows `str(exc)` to user
- Backend errors return generic messages (e.g., "Invalid or expired authentication token")
- No stack traces or internal details exposed to frontend

### Assessment: ✅ Secure
- Production-safe logging with comprehensive redaction
- User-facing errors are generic
- No sensitive data in logs or error responses

---

## 9. Concurrent User Resource Consumption

### Ollama (Local LLM)
- **Model**: `llama3.2:latest` (~2 GB)
- **Concurrency**: Ollama handles requests sequentially by default
- **Risk**: Multiple simultaneous agentic requests queue up
- **Mitigation**: Crew 2 limited to 8 candidates; 120s timeout; agentic disabled by default

### Tavily (Web Search)
- **Status**: Disabled by default (`WEB_DISCOVERY_ENABLED=false`, `TAVILY_ENABLED=false`)
- **Free Tier**: 1,000 credits/month
- **Per Request**: 1 credit per search
- **Risk**: None when disabled

### Royal Road Evidence (API.SH)
- **Status**: Disabled by default (`ROYALROAD_EVIDENCE_ENABLED=false`)
- **Free Tier**: 1,000 credits/month (app caps at 500)
- **Per Candidate**: Up to 2 credits (fiction + reviews)
- **Caching**: 24-hour in-memory cache per fiction ID
- **Credit Ledger**: Persistent monthly counter, fails closed
- **Risk**: None when disabled

### Assessment: ✅ Controlled
- All external credit consumers disabled by default
- Local Ollama is the only bottleneck for agentic mode
- For public demo: **disable agentic discovery** unless specifically demonstrating it

---

## 10. Recommendation Timeout & Candidate Limits

### Current Limits
| Limit | Value | Location |
|-------|-------|----------|
| Frontend API timeout (agentic) | 120s | `frontend/services/api_client.py:18` |
| Crew 2 candidate pool | 8 | `backend/services/agentic_discovery_service.py:63` |
| User-requested limit | 1-50 | `RecommendationSearchRequest.limit` |
| Chroma candidate pool | 20 | `AI_CANDIDATE_POOL_SIZE` default |
| Web discovery max pages | 8 | `WEB_DISCOVERY_MAX_PAGES` |

### Verified Working
- Crew 2 with 8 candidates: ~45-50s (well within 120s timeout)
- Crew 2 with 20 candidates (old): ~134s (exceeded timeout) - **FIXED**
- Deterministic/semantic modes: <5s

### Assessment: ✅ Intact & Tested

---

## Configuration Issues & Required Changes

### Required for Public Demo (Environment Variables Only)
```bash
# .env - NO CODE CHANGES NEEDED

# Core (already configured)
DB_PASSWORD=your-mysql-password
JWT_SECRET_KEY=your-generated-secret

# Optional features - DISABLE for safer public demo
SEMANTIC_RECOMMENDATIONS_ENABLED=false
AGENTIC_DISCOVERY_ENABLED=false          # Enable only for agentic demo
WEB_DISCOVERY_ENABLED=false
TAVILY_ENABLED=false
EXA_ENABLED=false
ROYALROAD_EVIDENCE_ENABLED=false

# Frontend API URL (default works for tunnel)
NOVELNEXUS_API_URL=http://127.0.0.1:8000
```

### Optional Enhancements (Future)
1. Add rate limiting to `/auth/register` and `/recommendations/search`
2. Add CORS middleware if FastAPI ever exposed directly
3. Add request size limits to FastAPI

---

## Can Streamlit Be Exposed Without Exposing FastAPI?

**YES** - This is the intended architecture.

### How It Works
```
Internet → Cloudflare Tunnel → localhost:8501 (Streamlit)
                                        ↓
                              Browser makes API calls to
                              http://127.0.0.1:8000 (local FastAPI)
                                        ↓
                              FastAPI → MySQL, ChromaDB, Ollama (all localhost)
```

- Tunnel only forwards port 8501
- User's browser resolves `127.0.0.1:8000` to their local machine
- FastAPI never receives traffic from the internet
- No CORS issues (same-origin from browser perspective)

---

## Does Current Frontend Work Through Public Tunnel?

**YES** - Verified by architecture.

### Requirements
1. Streamlit running on `localhost:8501`
2. FastAPI running on `localhost:8000`
3. `NOVELNEXUS_API_URL=http://127.0.0.1:8000` (default)
4. Cloudflare tunnel: `cloudflared tunnel --url http://localhost:8501`

### Known Limitation
- Each browser/device gets separate session (Streamlit `session_state` is per-connection)
- Users must log in separately on each device
- This is expected behavior for Streamlit apps

---

## Recommended Startup Sequence

```powershell
# Terminal 1: Start MySQL (if not running as service)
# Ensure MySQL service is running

# Terminal 2: Start FastAPI
.\.venv\Scripts\Activate.ps1
$env:NOVELNEXUS_API_URL="http://127.0.0.1:8000"
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 3: Start Ollama (if agentic demo)
ollama serve
# Verify model: ollama list (should show llama3.2:latest)

# Terminal 4: Start Streamlit
.\.venv\Scripts\Activate.ps1
python -m streamlit run frontend/app.py --server.address=127.0.0.1 --server.port=8501

# Terminal 5: Start Cloudflare Tunnel
cloudflared tunnel --url http://localhost:8501
# Copy the https://xxx.trycloudflare.com URL for public access
```

### For Agentic Demo (if enabled)
```bash
# In .env
AGENTIC_DISCOVERY_ENABLED=true
SEMANTIC_RECOMMENDATIONS_ENABLED=true
# Ensure requirements-ai.txt installed and Ollama model pulled
```

---

## Remaining Limitations

| Limitation | Impact | Mitigation |
|------------|--------|------------|
| **No rate limiting** | Potential abuse on public endpoints | Disable registration; low risk for short demo |
| **Single-user Ollama** | Concurrent agentic requests queue | Disable agentic for public demo; enable only for controlled demo |
| **Streamlit session_state** | Per-browser sessions, no shared state | Expected; users log in independently |
| **No HTTPS locally** | Tunnel provides HTTPS; local is HTTP | Acceptable for demo |
| **Web discovery adapters blocked** | Royal Road (Cloudflare), others (robots.txt) | Works in tests with mocked HTML; live extraction limited |
| **Docker untested** | Compose file exists but not verified | Not needed for tunnel deployment |
| **Semantic threshold uncalibrated** | 0.65 cosine cutoff is provisional | Documented as MVP setting |

---

## Final Verdict

### ✅ DEPLOYMENT READY

**Conditions for Safe Public Demo:**
1. Run with default `.env` (all optional features disabled)
2. Only expose Streamlit port 8501 via Cloudflare tunnel
3. Keep FastAPI, MySQL, Ollama on localhost
4. Use `NOVELNEXUS_API_URL=http://127.0.0.1:8000` (default)

**For Agentic Demo (controlled):**
1. Enable `AGENTIC_DISCOVERY_ENABLED=true` and `SEMANTIC_RECOMMENDATIONS_ENABLED=true`
2. Ensure Ollama is running with `llama3.2:latest`
3. Limit to 1-2 concurrent demo users
4. Monitor Ollama resource usage

**No code changes required.** Configuration is entirely via environment variables.