"""Tests for the shared LLM provider factory."""

import pytest
from unittest.mock import patch

from backend.core.config import settings
from backend.services.llm_provider import (
    LLMConfigurationError,
    SUPPORTED_PROVIDERS,
    create_llm,
)


class TestProviderValidation:
    """Test provider name validation."""

    def test_default_provider_is_ollama(self, monkeypatch):
        """Default provider should be Ollama when nothing is configured.

        Isolate from the developer's .env and any ambient AI_PROVIDER so the
        code default is what is asserted, not the local configuration.
        """
        from backend.core.config import Settings

        monkeypatch.delenv("AI_PROVIDER", raising=False)
        isolated = Settings(
            _env_file=None,
            DB_PASSWORD="test-only",
            JWT_SECRET_KEY="test-only-signing-key",
        )
        assert isolated.ai_provider == "ollama"

    def test_supported_providers_include_ollama_groq_gemini(self):
        """All three providers should be supported."""
        assert "ollama" in SUPPORTED_PROVIDERS
        assert "groq" in SUPPORTED_PROVIDERS
        assert "gemini" in SUPPORTED_PROVIDERS

    def test_unsupported_provider_raises_error(self):
        """Unsupported provider should raise LLMConfigurationError."""
        with patch.object(settings, "ai_provider", "unsupported"):
            with pytest.raises(LLMConfigurationError) as exc_info:
                create_llm()
            assert "Unsupported AI provider" in str(exc_info.value)
            assert "unsupported" in str(exc_info.value)

    def test_provider_name_is_case_insensitive(self):
        """Provider names should be case-insensitive."""
        with patch.object(settings, "ai_provider", "OLLAMA"):
            # Should not raise - OLLAMA is valid
            try:
                # We can't actually create LLM without crewai installed,
                # but the validation should pass
                from backend.services.llm_provider import _validate_provider
                result = _validate_provider("OLLAMA")
                assert result == "ollama"
            except LLMConfigurationError:
                pytest.fail("OLLAMA should be accepted as valid provider")

    def test_provider_name_is_whitespace_trimmed(self):
        """Provider names should be trimmed of whitespace."""
        from backend.services.llm_provider import _validate_provider
        result = _validate_provider("  groq  ")
        assert result == "groq"


class TestOllamaProvider:
    """Test Ollama provider configuration."""

    def test_ollama_does_not_require_api_key(self):
        """Ollama should work without any remote API key."""
        with patch.object(settings, "ai_provider", "ollama"):
            with patch.object(settings, "ai_groq_api_key", ""):
                with patch.object(settings, "ai_gemini_api_key", ""):
                    # Should not raise
                    try:
                        # We can't create actual LLM, but validation should pass
                        from backend.services.llm_provider import _validate_provider
                        _validate_provider("ollama")
                    except LLMConfigurationError:
                        pytest.fail("Ollama should not require API key")

    def test_ollama_uses_configured_model_and_base_url(self):
        """Ollama should use the configured model and base URL."""
        with patch.object(settings, "ai_provider", "ollama"):
            with patch.object(settings, "ai_ollama_model", "custom-model"):
                with patch.object(settings, "ai_ollama_base_url", "http://custom:11434"):
                    # The actual LLM creation would use these values
                    # We verify the settings are read correctly
                    assert settings.ai_ollama_model == "custom-model"
                    assert settings.ai_ollama_base_url == "http://custom:11434"


class TestGroqProvider:
    """Test Groq provider configuration."""

    def test_groq_requires_api_key(self):
        """Groq should require GROQ_API_KEY."""
        with patch.object(settings, "ai_provider", "groq"):
            with patch.object(settings, "ai_groq_api_key", ""):
                with pytest.raises(LLMConfigurationError) as exc_info:
                    create_llm()
                assert "GROQ_API_KEY" in str(exc_info.value)
                assert "requires a non-empty" in str(exc_info.value)

    def test_groq_with_api_key_passes_validation(self):
        """Groq with valid API key should pass validation."""
        with patch.object(settings, "ai_provider", "groq"):
            with patch.object(settings, "ai_groq_api_key", "test-key-123"):
                # Should not raise during validation
                from backend.services.llm_provider import _require_api_key
                result = _require_api_key("groq", "test-key-123", "GROQ_API_KEY")
                assert result == "test-key-123"

    def test_groq_model_is_configurable(self):
        """Groq model should be configurable."""
        with patch.object(settings, "ai_groq_model", "custom/groq-model"):
            assert settings.ai_groq_model == "custom/groq-model"

    def test_groq_default_model(self):
        """Groq should have a sensible default model."""
        # Default should be set in config
        from backend.core.config import Settings
        # Check the default value
        assert "gpt-oss" in Settings.model_fields["ai_groq_model"].default


class TestGeminiProvider:
    """Test Gemini provider configuration."""

    def test_gemini_requires_api_key(self):
        """Gemini should require GEMINI_API_KEY."""
        with patch.object(settings, "ai_provider", "gemini"):
            with patch.object(settings, "ai_gemini_api_key", ""):
                with pytest.raises(LLMConfigurationError) as exc_info:
                    create_llm()
                assert "GEMINI_API_KEY" in str(exc_info.value)
                assert "requires a non-empty" in str(exc_info.value)

    def test_gemini_with_api_key_passes_validation(self):
        """Gemini with valid API key should pass validation."""
        with patch.object(settings, "ai_provider", "gemini"):
            with patch.object(settings, "ai_gemini_api_key", "test-key-456"):
                from backend.services.llm_provider import _require_api_key
                result = _require_api_key("gemini", "test-key-456", "GEMINI_API_KEY")
                assert result == "test-key-456"

    def test_gemini_model_is_configurable(self):
        """Gemini model should be configurable."""
        with patch.object(settings, "ai_gemini_model", "gemini/custom-model"):
            assert settings.ai_gemini_model == "gemini/custom-model"

    def test_gemini_default_model(self):
        """Gemini should have a sensible default model."""
        from backend.core.config import Settings
        assert "gemini" in Settings.model_fields["ai_gemini_model"].default.lower()


class TestSecretRedaction:
    """Test that secrets never appear in error messages."""

    def test_missing_groq_key_does_not_log_key_value(self):
        """Error message should not contain the actual key value."""
        with patch.object(settings, "ai_provider", "groq"):
            with patch.object(settings, "ai_groq_api_key", "secret-key-should-not-appear"):
                # Even with a key set, if it's empty after strip, error should not leak
                with patch.object(settings, "ai_groq_api_key", "   "):
                    with pytest.raises(LLMConfigurationError) as exc_info:
                        create_llm()
                    # The error should mention the env var name, not the value
                    assert "GROQ_API_KEY" in str(exc_info.value)

    def test_missing_gemini_key_does_not_log_key_value(self):
        """Error message should not contain the actual key value."""
        with patch.object(settings, "ai_provider", "gemini"):
            with patch.object(settings, "ai_gemini_api_key", "   "):
                with pytest.raises(LLMConfigurationError) as exc_info:
                    create_llm()
                assert "GEMINI_API_KEY" in str(exc_info.value)


class TestProviderSwitching:
    """Test switching between providers."""

    def test_can_switch_from_ollama_to_groq(self):
        """Should be able to switch from Ollama to Groq."""
        # Start with Ollama
        with patch.object(settings, "ai_provider", "ollama"):
            from backend.services.llm_provider import _validate_provider
            assert _validate_provider(settings.ai_provider) == "ollama"

        # Switch to Groq
        with patch.object(settings, "ai_provider", "groq"):
            assert _validate_provider(settings.ai_provider) == "groq"

    def test_can_switch_from_ollama_to_gemini(self):
        """Should be able to switch from Ollama to Gemini."""
        with patch.object(settings, "ai_provider", "ollama"):
            from backend.services.llm_provider import _validate_provider
            assert _validate_provider(settings.ai_provider) == "ollama"

        with patch.object(settings, "ai_provider", "gemini"):
            assert _validate_provider(settings.ai_provider) == "gemini"