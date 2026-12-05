# NovelNexus architecture

## Project overview

NovelNexus is a local-first novel catalog and personalized discovery
application. The implemented stack is a Streamlit frontend, a FastAPI backend,
SQLAlchemy persistence, and MySQL. It supports user accounts, profiles,
personal libraries, structured catalog metadata, deterministic recommendations,
optional local semantic search, and opt-in local multi-agent discovery.

This document covers implemented functionality only. Agentic discovery is
optional and disabled by default. The application does not include chapter RAG,
review analysis, external paid AI services, or Docker deployment.

## Technology and responsibilities

| Layer | Technology | Implemented responsibility |
| --- | --- | --- |
| Frontend | Streamlit | Registration/login, profile editing, Discover, catalog editing, recommendations, personal library |
| Frontend API client | `requests` | Calls the FastAPI routes and sends the user's Bearer token |
| API | FastAPI | Authentication, request validation, authorization, catalog/profile/library/recommendation routes |
| API schemas | Pydantic | Validates request values and shapes API responses |
| Services | Python | Authentication, catalog/library operations, deterministic and semantic ranking |
| ORM/database layer | SQLAlchemy 2 | Models, relationships, sessions, and queries |
| Database driver | PyMySQL | Connects SQLAlchemy to MySQL |
| Persistent database | MySQL 8 | Accounts, profiles, shared books, personal library entries, and normalized metadata |
| Schema history | Alembic | Baseline and versioned additive schema changes through revision 0003 |
| Optional semantic encoder | FastEmbed with `BAAI/bge-small-en-v1.5` | Local CPU text embeddings for one-turn catalog search |
| Optional vector index | ChromaDB | Persistent local index of shared book metadata; MySQL remains authoritative |
| Optional agent orchestration | CrewAI | Two sequential crews with four agents: preference, discovery, evaluation, and recommendation |
| Optional local language model | Ollama | Runs the configured local model, default `llama3.2:latest` |
| Logging | Python standard `logging` | Console and rotating file logs with sensitive-value redaction |

The application schema includes 11 application tables plus Alembic's
`alembic_version` table. The table definitions and relationships are described
in [database-schema.md](database-schema.md).

## Architecture diagram

```mermaid
flowchart LR
    USER[Reader] --> STREAMLIT[Streamlit frontend]
    STREAMLIT --> CLIENT[Frontend API client]
    CLIENT -->|HTTP and Bearer JWT| FASTAPI[FastAPI routers]

    FASTAPI --> AUTH[Auth dependency and services]
    FASTAPI --> PROFILE[Profile service]
    FASTAPI --> CATALOG[Book/catalog service]
    FASTAPI --> LIBRARY[Personal library service]
    FASTAPI --> RECS[Recommendation services]

    AUTH --> DBSESSION[SQLAlchemy session]
    PROFILE --> DBSESSION
    CATALOG --> DBSESSION
    LIBRARY --> DBSESSION
    RECS --> DBSESSION
    DBSESSION --> DRIVER[PyMySQL]
    DRIVER --> MYSQL[(MySQL)]

    RECS --> DETERMINISTIC[Deterministic profile scorer]
    RECS -->|Semantic enabled| SEMANTIC[FastEmbed CPU model]
    RECS -->|Agentic enabled| CREW[CrewAI four-agent workflow]
    CREW --> OLLAMA[Local Ollama model]
    CREW --> CHROMA[(Persistent ChromaDB catalog index)]
    CHROMA --> HYBRID[Hybrid ranking]
    SEMANTIC --> HYBRID[Hybrid ranking]
    DETERMINISTIC --> HYBRID
    HYBRID --> RECS

    FASTAPI --> LOGGING[Sanitized request and app logging]
    STREAMLIT --> LOGGING
```

## Frontend

`frontend/app.py` is the Streamlit application entry point. It provides:

- User registration, login, and logout.
- User profile and structured reading-preference editing.
- Discover search and catalog browsing.
- Manual catalog book entry and metadata editing.
- A basic Royal Road metadata import route where the source permits access.
- Personalized recommendations and personal library management.

`frontend/services/api_client.py` centralizes HTTP requests. The API base URL
comes from `NOVELNEXUS_API_URL`, defaulting to `http://127.0.0.1:8000`. The
client attaches the access token as a Bearer header for authenticated calls.

## FastAPI backend and routers

`backend/main.py` creates the FastAPI application and registers these routers:

| Router | Main responsibilities |
| --- | --- |
| `/auth` | Registration, login, and current-user lookup |
| `/profile` | Retrieve and update the authenticated user's profile and preferences |
| `/books` | Shared catalog listing, lookup, creation, metadata editing, and Royal Road metadata import |
| `/library` | Add, read, update, list, and remove the current user's personal library entries |
| `/recommendations` | Deterministic recommendations and natural-language semantic search |

FastAPI dependencies provide the current authenticated user and a SQLAlchemy
database session. Pydantic schemas validate request fields, limits, and
responses. Service modules hold the database and scoring logic outside the
route declarations.

## Authentication and JWT flow

Registration hashes passwords with the configured password-hashing library
(Argon2 through `pwdlib`). Login verifies the submitted password against its
stored hash and returns a signed JWT access token. The Streamlit frontend keeps
the token in its session state and sends it in the `Authorization: Bearer`
header.

The FastAPI `get_current_user` dependency verifies the token signature and
expiry, reads its subject, loads the corresponding user through SQLAlchemy,
and rejects missing or inactive accounts. Protected profile, library, book,
and recommendation operations use this authenticated user ID to scope private
data and catalog status.

```mermaid
sequenceDiagram
    actor Reader
    participant UI as Streamlit
    participant API as FastAPI auth routes
    participant Auth as Auth service
    participant DB as SQLAlchemy / MySQL

    Reader->>UI: Submit registration or login details
    UI->>API: POST /auth/register or POST /auth/login
    API->>Auth: Validate input and hash/verify password
    Auth->>DB: Create account or load account hash
    DB-->>Auth: Account result
    Auth-->>API: User or signed access token
    API-->>UI: JSON response
    UI->>UI: Keep token in Streamlit session state
    UI->>API: Protected request with Bearer JWT
    API->>DB: Validate token subject and load active user
    DB-->>API: Authenticated user
```

## SQLAlchemy and MySQL data layer

SQLAlchemy models define users, profiles, books, personal library entries,
normalized genres/themes/tags, and association tables. FastAPI's `get_db`
dependency opens a session from the configured SQLAlchemy session factory and
closes it after the request. The engine connects through PyMySQL to MySQL.

Books are shared catalog records. Each user's status, rating, chapter progress,
and personal notes are stored separately in `user_library_entries`; the
composite (`user_id`, `book_id`) key allows different readers to track the same
book independently. The nullable historical `books.status` field is retained
and is not treated as personal library state.

Genres are normalized and shared between user genre preferences and book
metadata. Themes and tags use separate shared vocabularies. Book-to-term
relationships are stored in composite-key join tables. Deleting a book or
metadata term removes its join rows; deleting a book does not delete shared
genre, theme, or tag vocabulary records.

The versioned schema is described by Alembic revisions:

1. `0001_baseline` describes the existing users, profiles, and books tables.
2. `0002_library_preferences` adds profile JSON preferences, normalized
   preferred genres, and personal library entries.
3. `0003_structured_book_metadata` adds nullable tone, pacing, and length
   fields plus normalized themes, tags, and book metadata associations.

Alembic tracks the active revision in `alembic_version`. The project's current
schema includes revision 0003. New schema changes should be introduced as
Alembic revisions rather than ad hoc application startup DDL.

## Recommendation engine

### Deterministic recommendations

`GET /recommendations/` uses the user's stored profile and the eligible shared
catalog. Books already in that user's library are excluded. The scorer prefers
structured genre, theme, tone, pacing, and length matches, then uses title and
description phrase matching for preferences without a structured match. A
preference contributes at most once. Category weights are 35% genres, 35%
themes, 10% tones, 10% pacing, and 10% length, normalized over the categories
the user supplied. Explicit avoided-content matches deduct up to 30 points.
Results include matching evidence and a deterministic explanation.

### Optional semantic search

`POST /recommendations/search` accepts a one-turn natural-language query. The
feature is disabled by default through
`SEMANTIC_RECOMMENDATIONS_ENABLED=false`. When enabled, the backend lazily loads
FastEmbed's `BAAI/bge-small-en-v1.5` on CPU and reuses it in that backend
process. The model cache path is controlled by `SEMANTIC_MODEL_CACHE_DIR`.
FastEmbed is an optional dependency in `requirements-ai.txt`, not a base
application requirement.

The search document uses the catalog title, author, description, genres,
themes, tags, tone, pacing, and length. It does not use chapter text. The base
semantic path embeds candidates in-process. The optional agentic path persists
catalog embeddings and metadata locally in ChromaDB; queries and user preferences
are not stored there or in MySQL by this workflow.

For cosine similarity `c`, the current fixed mapping is:

```text
if c < 0.65: omit the candidate
semantic_relevance = 100 * (c - 0.65) / (1.0 - 0.65)
hybrid_score = clamp(
    0.70 * semantic_relevance
    + 0.30 * deterministic_positive_profile_score
    - avoid_content_penalty,
    0,
    100,
)
```

The 0.65 cutoff is provisional and has not been calibrated against a large,
labeled catalog. A disabled or unavailable semantic provider falls back to
deterministic recommendations and labels the response accordingly. The
existing deterministic `GET /recommendations/` remains available.

### Optional CrewAI discovery

When `AGENTIC_DISCOVERY_ENABLED=true`, the authenticated
`POST /recommendations/search` request runs four CrewAI agents across two
sequential crews, all configured with the same local Ollama model
(`AI_OLLAMA_MODEL`, default `llama3.2:latest`). Backend hybrid scoring runs
between the two crews, so the execution order is:

1. **Novel Preference Analyst** (first crew) returns Pydantic-validated genre,
   theme, tone, pacing, length, and avoided-content terms. The service accepts
   extracted terms only when their normalized phrase occurs in the request,
   preventing the model from silently adding user preferences.
2. **Novel Discovery Researcher** (first crew) must call a CrewAI tool that
   queries the Chroma book index. Chroma is restricted to IDs from the current
   user's eligible MySQL catalog candidates, preserving personal-library
   exclusions. Its selected IDs are intersected with the backend's initial
   vector retrieval before scoring.
3. **Backend hybrid scoring** (not an agent) ranks the selected candidates with
   the existing deterministic profile score and Chroma similarity, and attaches
   Royal Road source evidence to the top `limit` candidates.
4. **Novel Evaluation Analyst** (second crew) assesses every scored candidate
   using only supplied catalog metadata and source evidence, keeping synopsis
   and structured-metadata assessment separate from source ratings and review
   evidence. It marks unavailable evidence honestly and reports recurring review
   findings only when at least two distinct review IDs support them.
5. **Recommendation Analyst** (second crew) receives the Evaluation Analyst's
   per-candidate assessments together with the backend hybrid scores, then ranks
   every candidate by personal suitability (not popularity) and returns a
   concise, evidence-grounded rationale. Book records and metadata remain
   serialized from MySQL; model interpretations are explicitly labeled as
   inference, not verified fact.

The two crews run sequentially (`Process.sequential`): the first crew's
preference and discovery tasks feed backend scoring, and the second crew's
evaluation task feeds the recommendation task through CrewAI task `context`.

Before retrieval, the service compares each current catalog document hash with
Chroma metadata. It embeds and upserts new or changed catalog records and
removes IDs no longer present in MySQL. Chroma stores only catalog documents
built from title, author, description, structured metadata, and scalar metadata;
it never stores chapters, user preferences, or queries. The existing fixed
cosine mapping, `0.65` cutoff, deterministic profile contribution, and
avoid-content penalty remain the scoring authority. If optional packages,
Ollama, the model, or the agent workflow is unavailable, the endpoint reports a
fallback message and uses the existing semantic path when enabled, otherwise
the deterministic path. CrewAI telemetry is disabled for this local workflow.
Startup does not load AI packages, models, or Chroma.

## Logging

The backend and frontend use the standard Python logging module. Logs go to
the console and `logs/novelnexus.log`, which rotates at 5 MiB and retains five
backup files. HTTP middleware records method, route template, status, and
duration. Sensitive values such as passwords, authorization tokens, JWTs,
email addresses, request bodies, and query strings are redacted or omitted.
Semantic search diagnostics avoid logging the user's query text.

## Main request and data flow

```mermaid
sequenceDiagram
    actor Reader
    participant UI as Streamlit Discover
    participant Client as API client
    participant API as FastAPI
    participant Auth as JWT dependency
    participant Service as Route service
    participant DB as SQLAlchemy / MySQL
    participant Model as Optional FastEmbed
    participant Crew as Optional CrewAI
    participant Ollama as Local Ollama
    participant Chroma as Persistent ChromaDB

    Reader->>UI: Search or request recommendations
    UI->>Client: Call selected endpoint
    Client->>API: HTTP request with Bearer JWT
    API->>Auth: Validate token and current user
    Auth->>DB: Load user
    DB-->>Auth: User record
    API->>Service: Validated request and user ID
    Service->>DB: Load profile, library exclusions, and catalog metadata
    DB-->>Service: User-scoped context and eligible books
    opt Semantic search enabled
        Service->>Model: Embed query and catalog metadata text
        Model-->>Service: Vectors for in-memory cosine scoring
    end
    opt Agentic discovery enabled
        Service->>Chroma: Sync changed catalog documents and search eligible IDs
        Chroma-->>Service: Candidate IDs and cosine distances
        Service->>Crew: Run preference and discovery tasks (crew 1)
        Crew->>Ollama: Local model inference
        Ollama-->>Crew: Structured preferences and candidate IDs
        Crew-->>Service: Validated preferences and selected IDs
        Service->>Service: Backend hybrid scoring and source evidence
        Service->>Crew: Run evaluation and recommendation tasks (crew 2)
        Crew->>Ollama: Local model inference
        Ollama-->>Crew: Evaluations and ranked rationale
        Crew-->>Service: Labeled interpretations and ranking
    end
    Service-->>API: Ranked recommendations and evidence
    API-->>Client: Validated JSON response
    Client-->>UI: Parsed response
    UI-->>Reader: Recommendation cards and explanations
```

## Demonstration scope

The current implementation demonstrates API architecture, JWT authentication,
relational schema design, per-user data isolation, additive Alembic migrations,
structured metadata, deterministic explainable ranking, optional local
embeddings, and regression tests using isolated SQLite databases.

The catalog currently contains only a small number of books. The semantic
threshold is a provisional setting, so the project demonstrates the retrieval
pipeline and its evaluation points rather than proven recommendation quality.

## Optional Royal Road evidence provider (free tier only)

The Novel Evaluation Analyst can receive genuine Royal Road rating and review
evidence from the external **API.SH** provider (a third-party dependency, not
affiliated with NovelNexus or Royal Road). The feature is disabled by default and
is **free tier only**; the project configuration does not permit paid usage,
top-ups, subscriptions, or fallback paid providers.

Enablement requires both `ROYALROAD_EVIDENCE_ENABLED=true` and a non-empty
`ROYALROAD_API_KEY`. When either is false, `fetch_candidate_evidence` returns
empty evidence and makes no network request. The key is sent only in the
`x-api-key` header and is never logged.

Flow: `royalroad_evidence_service.fetch_candidate_evidence(book)` →
`CandidateEvaluationEvidence` → the existing Novel Evaluation Analyst and
Recommendation Analyst tasks. The adapter is wired as the default
`evidence_provider` in `agentic_discovery_service.search_with_agents` only when
enabled and configured; otherwise the previous empty-evidence behavior is
preserved. MySQL remains the source of truth; full review text is not stored in
MySQL or ChromaDB.

Cost and safety behavior (per the researched API.SH documentation):

- Free tier is limited to 1,000 credits per month; each fiction and reviews
  request costs one credit, so one uncached candidate can cost up to two credits.
- At most one fiction request and one page-1 reviews request are made per
  Royal Road fiction ID per 24-hour in-memory cache lifetime; empty results are
  cached too, and failed requests are never retried.
- Only the final limited candidate set is enriched; only Royal Road books with a
  numeric external ID are eligible. Non-Royal-Road books receive empty evidence.
- Timeouts, HTTP errors, malformed responses, and invalid IDs degrade to empty
  evidence without crashing the recommendation request. Chapter content is never
  fetched.
- Ratings map the genuine overall score and rating count (scale 5); reviews map
  genuine IDs, text (capped at 10,000 characters), and URLs. AI sentiment and
  interpretations remain separate from source data, and recurring findings still
  require at least two distinct review IDs.

A persistent local monthly credit ledger (`backend/services/credit_ledger.py`,
file at `ROYALROAD_CREDIT_LEDGER_PATH`) enforces a hard application-side cap
(`ROYALROAD_MONTHLY_CREDIT_LIMIT`, default 500, below the documented 1,000 free
credits). One credit is reserved and persisted before each request under a lock,
so concurrent requests cannot exceed the cap and usage survives restarts. The
ledger stores only the UTC month and a credit count — never keys, review text, or
novel content. Reservations are not refunded on timeout/failure (the provider may
have processed a timed-out request), and failed requests are never retried. The
HTTP timeout is a finite 120 seconds, matching the provider's guidance.

This optional integration is not exercised by the default test suite, which makes
no real API requests.
