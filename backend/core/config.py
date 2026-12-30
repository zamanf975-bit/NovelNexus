
from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "NovelNexus"
    app_env: str = "development"
    debug: bool = True

    # MySQL configuration
    db_host: str = "localhost"
    db_port: int = 3306
    db_name: str = "novelnexus_db"
    db_user: str = "novelnexus_app"
    db_password: str = ""

    # JWT configuration
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Comma-separated browser origins allowed to call this API from a
    # browser (Phase N1: the Next.js frontend is cross-origin, unlike the
    # server-to-server Streamlit frontend). Production must list the
    # deployed frontend origin(s), e.g. https://your-app.vercel.app.
    cors_allow_origins: str = "http://localhost:3000,http://127.0.0.1:3000,https://novelnexus-alpha.vercel.app"

    # Google Sign-In (OpenID Connect). The client secret is used only by the
    # backend (never exposed to the frontend). Redirect URI is for the OAuth
    # code flow; it must use the same host as the frontend's API base URL so the
    # g_oauth_state cookie is returned to the callback. Local uses
    # http://127.0.0.1, production must use HTTPS.
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://127.0.0.1:8000/auth/google/callback"
    # Where to send the browser after the backend completes Google sign-in
    # (the Streamlit base URL). Local uses http://localhost; prod uses HTTPS.
    google_frontend_redirect_uri: str = "http://localhost:8501"

    # Optional semantic search. The model is loaded only when search is enabled
    # and a request actually reaches the semantic provider.
    semantic_recommendations_enabled: bool = False
    semantic_model_cache_dir: str = "models/fastembed"

    # Optional local agent workflow. AI dependencies are imported only when this
    # setting is enabled and a natural-language search is submitted.
    agentic_discovery_enabled: bool = False
    # LLM provider selection: "ollama" (local), "groq" (remote), or "gemini" (remote).
    ai_provider: str = "ollama"
    ai_ollama_base_url: str = "http://127.0.0.1:11434"
    ai_ollama_model: str = "llama3.2:latest"
    # Remote provider credentials (only required when the corresponding provider is selected).
    # Accept the documented GROQ_API_KEY / GEMINI_API_KEY names first, while still
    # honoring the legacy AI_GROQ_API_KEY / AI_GEMINI_API_KEY names.
    ai_groq_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("GROQ_API_KEY", "AI_GROQ_API_KEY"),
    )
    ai_groq_model: str = "openai/gpt-oss-120b"
    ai_gemini_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("GEMINI_API_KEY", "AI_GEMINI_API_KEY"),
    )
    ai_gemini_model: str = "gemini-2.5-flash"
    chroma_persist_directory: str = "chroma_data"
    chroma_collection_name: str = "novelnexus_books"
    ai_candidate_pool_size: int = 20

    # Optional hybrid web discovery. Disabled by default and inert unless both
    # the feature flag and a provider key/seed are explicitly configured. The
    # adapters never perform paid actions and hard-stop on quota exhaustion.
    web_discovery_enabled: bool = False
    direct_scraping_enabled: bool = False
    tavily_enabled: bool = False
    tavily_api_key: str = ""
    # Tavily per-request budget (maximum starting limits, not mandatory usage).
    tavily_basic_searches_per_request: int = 4
    tavily_advanced_searches_per_request: int = 2
    tavily_extracts_per_request: int = 8
    tavily_cache_ttl_seconds: int = 3600
    # Persisted Tavily credit ledger (Phase L1). Free Researcher tier is
    # 1,000 credits/month; the monthly cap below must stay <= that unless the
    # account tier changes. Reservations are counted per actual API call and
    # settled against documented Tavily billing rules. Disabled-by-default
    # feature flags mean no live calls happen until explicitly enabled.
    tavily_monthly_credit_limit: int = 1000
    tavily_daily_credit_limit: int = 150
    tavily_credit_ledger_path: str = "data/tavily_credit_usage.json"
    # Deterministic live-research orchestrator (Phase L1). OFF by default:
    # enabling it makes /recommendations/search run catalog + Open Library +
    # Tavily retrieval in parallel within the deadline budgets below. Tavily
    # additionally requires tavily_enabled and a configured API key.
    live_research_enabled: bool = False
    live_research_llm_enabled: bool = False
    live_research_soft_deadline_seconds: float = 25.0
    live_research_hard_deadline_seconds: float = 45.0
    live_research_max_concurrency: int = 4
    openrouter_api_key: str = ""
    openrouter_model: str = "openrouter/free"
    # Comma-separated seed URLs for direct (search-free) discovery. Empty by
    # default so no network request is made until the user configures sources.
    web_discovery_seed_urls: str = ""
    web_discovery_timeout_seconds: int = 10
    web_discovery_max_pages: int = 8
    web_discovery_min_interval_seconds: float = 1.0

    # Optional Royal Road rating/review evidence via the external API.SH
    # provider. FREE TIER ONLY: disabled by default and requires a non-empty
    # API key. The adapter never performs paid actions and caches results for
    # 24 hours to avoid repeat credit spend.
    royalroad_evidence_enabled: bool = False
    royalroad_api_key: str = ""
    royalroad_evidence_base_url: str = "https://api.api.sh"
    # Conservative application-side hard cap (below the documented 1,000 free
    # credits/month). Local persistent ledger of request metadata only.
    royalroad_monthly_credit_limit: int = 500
    royalroad_credit_ledger_path: str = "data/royalroad_credit_usage.json"

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug_setting(cls, value):
        """Accept normal boolean values and common environment labels."""
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"development", "dev", "debug"}:
                return True
            if normalized in {"release", "production", "prod"}:
                return False
        return value

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


settings = Settings()

