"""Shared LLM factory for provider-independent CrewAI inference.

Supports Ollama (local), Groq (remote), and Gemini (remote) via LiteLLM.
All providers use the same CrewAI LLM interface with temperature=0.
"""

from __future__ import annotations

from backend.core.config import settings
from backend.core.logging_config import get_logger

logger = get_logger("novelnexus.backend.llm_provider")

SUPPORTED_PROVIDERS = frozenset({"ollama", "groq", "gemini"})

# Groq's OpenAI-compatible endpoint rejects CrewAI/Instructor's default
# tool-call structured-output mode for some models (e.g. gpt-oss-120b emits a
# tool name absent from the request's declared tools). For Groq only, force
# Instructor's JSON mode at the from_litellm boundary. Other providers keep the
# CrewAI default (tool-call) behavior unchanged.
_ACTIVE_PROVIDER: dict[str, str | None] = {"value": None}
_PATCH_STATE: dict[str, bool] = {"installed": False}


def _resolve_structured_mode(provider: str | None, mode: object) -> object:
    """Return the Instructor mode to use for a provider.

    Pure and side-effect free so it can be unit tested without network access.
    Only Groq + the default tool-call mode is switched to JSON mode.
    """
    from instructor import Mode

    if provider == "groq" and mode is Mode.TOOLS:
        return Mode.JSON
    return mode


def _ensure_instructor_json_mode_patch() -> None:
    """Install a Groq-scoped wrapper around instructor.from_litellm once."""
    if _PATCH_STATE["installed"]:
        return
    import instructor

    original = instructor.from_litellm

    def _wrapper(completion, mode=None, **kwargs):
        if mode is None:
            from instructor import Mode

            mode = Mode.TOOLS
        resolved = _resolve_structured_mode(_ACTIVE_PROVIDER["value"], mode)
        return original(completion, mode=resolved, **kwargs)

    instructor.from_litellm = _wrapper
    _PATCH_STATE["installed"] = True


def _strip_cache_breakpoint_for_groq(llm: object) -> None:
    """Drop CrewAI's ``cache_breakpoint`` marker before Groq requests.

    Groq's OpenAI-compatible endpoint rejects the non-standard
    ``cache_breakpoint`` message property that CrewAI adds for prompt caching.
    Wrap only this Groq LLM instance's message formatter so the marker is
    removed while native tool definitions and all other messages are preserved.
    Ollama and Gemini instances are never wrapped.
    """
    original = getattr(llm, "_format_messages_for_provider", None)
    if original is None:
        return

    def _formatter(messages):
        formatted = original(messages)
        for message in formatted:
            if isinstance(message, dict):
                message.pop("cache_breakpoint", None)
        return formatted

    try:
        llm._format_messages_for_provider = _formatter  # type: ignore[attr-defined]
    except Exception as exc:  # pragma: no cover - defensive only
        logger.warning(
            "Could not install Groq cache_breakpoint strip wrapper error_type=%s",
            type(exc).__name__,
        )


class LLMConfigurationError(Exception):
    """Raised when LLM provider configuration is invalid."""


def _validate_provider(provider: str) -> str:
    """Validate and normalize the provider name."""
    normalized = provider.strip().lower()
    if normalized not in SUPPORTED_PROVIDERS:
        supported = ", ".join(sorted(SUPPORTED_PROVIDERS))
        raise LLMConfigurationError(
            f"Unsupported AI provider '{provider}'. "
            f"Supported providers: {supported}."
        )
    return normalized


def _require_api_key(provider: str, api_key: str, env_var: str) -> str:
    """Validate that a remote provider has a non-empty API key."""
    if not api_key or not api_key.strip():
        raise LLMConfigurationError(
            f"AI provider '{provider}' requires a non-empty {env_var}. "
            f"Set {env_var} in your .env file or environment."
        )
    return api_key.strip()


def create_llm():
    """Create a CrewAI LLM instance for the configured provider.

    Returns:
        A CrewAI LLM instance configured with the selected provider.

    Raises:
        LLMConfigurationError: If the provider is unsupported or required
            credentials are missing.
    """
    from crewai import LLM

    provider = _validate_provider(settings.ai_provider)
    _ACTIVE_PROVIDER["value"] = provider

    if provider == "ollama":
        logger.debug(
            "Creating Ollama LLM provider model=%s base_url=%s",
            settings.ai_ollama_model,
            settings.ai_ollama_base_url,
        )
        return LLM(
            model=f"ollama/{settings.ai_ollama_model}",
            base_url=settings.ai_ollama_base_url,
            temperature=0,
        )

    if provider == "groq":
        api_key = _require_api_key("groq", settings.ai_groq_api_key, "GROQ_API_KEY")
        _ensure_instructor_json_mode_patch()
        logger.debug(
            "Creating Groq LLM provider model=%s",
            settings.ai_groq_model,
        )
        llm = LLM(
            model=f"groq/{settings.ai_groq_model}",
            api_key=api_key,
            temperature=0,
        )
        _strip_cache_breakpoint_for_groq(llm)
        return llm

    if provider == "gemini":
        api_key = _require_api_key(
            "gemini", settings.ai_gemini_api_key, "GEMINI_API_KEY"
        )
        logger.debug(
            "Creating Gemini LLM provider model=%s",
            settings.ai_gemini_model,
        )
        return LLM(
            model=f"gemini/{settings.ai_gemini_model}",
            api_key=api_key,
            temperature=0,
        )

    # This should never be reached due to _validate_provider
    raise LLMConfigurationError(f"Unhandled provider: {provider}")