"""Regression tests for GROQ_API_KEY / GEMINI_API_KEY env-var mapping.

These verify that the documented variable names populate the corresponding
Settings fields, that the legacy AI_GROQ_API_KEY / AI_GEMINI_API_KEY names
still work, that missing keys stay empty, and that secrets never leak into
error messages. No live API calls are made and no real keys are used.
"""

from __future__ import annotations

import pytest
from unittest.mock import patch

from backend.core.config import Settings, settings
from backend.services.llm_provider import LLMConfigurationError, create_llm

# Required base fields that have no defaults; supplied explicitly so these
# tests never depend on the developer's real .env file.
_BASE_KWARGS = {"DB_PASSWORD": "test-only", "JWT_SECRET_KEY": "test-only-signing-key"}

_PROVIDER_ENV_NAMES = (
    "GROQ_API_KEY",
    "AI_GROQ_API_KEY",
    "GEMINI_API_KEY",
    "AI_GEMINI_API_KEY",
)


@pytest.fixture(autouse=True)
def _clear_provider_env(monkeypatch):
    """Ensure no ambient provider key in os.environ overrides the temp .env."""
    for name in _PROVIDER_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


def _settings_from(tmp_path, content: str) -> Settings:
    env_file = tmp_path / ".env.test"
    env_file.write_text(content, encoding="utf-8")
    return Settings(_env_file=str(env_file), **_BASE_KWARGS)


class TestGroqAlias:
    def test_documented_groq_api_key_populates_field(self, tmp_path):
        result = _settings_from(tmp_path, "GROQ_API_KEY=doc-key-123\n")
        assert result.ai_groq_api_key == "doc-key-123"

    def test_legacy_ai_groq_api_key_still_populates_field(self, tmp_path):
        result = _settings_from(tmp_path, "AI_GROQ_API_KEY=legacy-key-456\n")
        assert result.ai_groq_api_key == "legacy-key-456"

    def test_documented_name_takes_precedence_over_legacy(self, tmp_path):
        content = "GROQ_API_KEY=doc-wins\nAI_GROQ_API_KEY=legacy-loses\n"
        result = _settings_from(tmp_path, content)
        assert result.ai_groq_api_key == "doc-wins"

    def test_missing_groq_key_is_empty(self, tmp_path):
        result = _settings_from(tmp_path, "AI_GROQ_MODEL=x\n")
        assert result.ai_groq_api_key == ""


class TestGeminiAlias:
    def test_documented_gemini_api_key_populates_field(self, tmp_path):
        result = _settings_from(tmp_path, "GEMINI_API_KEY=doc-gem-789\n")
        assert result.ai_gemini_api_key == "doc-gem-789"

    def test_legacy_ai_gemini_api_key_still_populates_field(self, tmp_path):
        result = _settings_from(tmp_path, "AI_GEMINI_API_KEY=legacy-gem-000\n")
        assert result.ai_gemini_api_key == "legacy-gem-000"

    def test_documented_name_takes_precedence_over_legacy(self, tmp_path):
        content = "GEMINI_API_KEY=doc-gem-wins\nAI_GEMINI_API_KEY=legacy-gem-loses\n"
        result = _settings_from(tmp_path, content)
        assert result.ai_gemini_api_key == "doc-gem-wins"

    def test_missing_gemini_key_is_empty(self, tmp_path):
        result = _settings_from(tmp_path, "AI_GEMINI_MODEL=x\n")
        assert result.ai_gemini_api_key == ""


class TestProviderValidationStillWorks:
    def test_groq_missing_key_raises_with_env_var_name(self, tmp_path):
        with patch.object(settings, "ai_provider", "groq"):
            with patch.object(settings, "ai_groq_api_key", ""):
                with pytest.raises(LLMConfigurationError) as exc_info:
                    create_llm()
                message = str(exc_info.value)
                assert "GROQ_API_KEY" in message
                assert "requires a non-empty" in message

    def test_gemini_missing_key_raises_with_env_var_name(self, tmp_path):
        with patch.object(settings, "ai_provider", "gemini"):
            with patch.object(settings, "ai_gemini_api_key", ""):
                with pytest.raises(LLMConfigurationError) as exc_info:
                    create_llm()
                message = str(exc_info.value)
                assert "GEMINI_API_KEY" in message
                assert "requires a non-empty" in message

    def test_unsupported_provider_still_raises(self, tmp_path):
        with patch.object(settings, "ai_provider", "unsupported"):
            with pytest.raises(LLMConfigurationError) as exc_info:
                create_llm()
            assert "Unsupported AI provider" in str(exc_info.value)


class TestSecretRedaction:
    def test_missing_gemini_error_does_not_leak_groq_secret(self, tmp_path):
        secret = "super-secret-groq-value-must-not-leak"
        with patch.object(settings, "ai_provider", "gemini"):
            with patch.object(settings, "ai_groq_api_key", secret):
                with patch.object(settings, "ai_gemini_api_key", ""):
                    with pytest.raises(LLMConfigurationError) as exc_info:
                        create_llm()
                    assert secret not in str(exc_info.value)

    def test_missing_groq_error_does_not_leak_gemini_secret(self, tmp_path):
        secret = "super-secret-gemini-value-must-not-leak"
        with patch.object(settings, "ai_provider", "groq"):
            with patch.object(settings, "ai_gemini_api_key", secret):
                with patch.object(settings, "ai_groq_api_key", ""):
                    with pytest.raises(LLMConfigurationError) as exc_info:
                        create_llm()
                    assert secret not in str(exc_info.value)


class TestRealEnvLoads:
    """Confirm the shipped .env variable names now load (booleans only)."""

    def test_documented_names_are_wired(self):
        groq_field = Settings.model_fields["ai_groq_api_key"]
        gemini_field = Settings.model_fields["ai_gemini_api_key"]
        groq_choices = list(groq_field.validation_alias.choices)
        gemini_choices = list(gemini_field.validation_alias.choices)
        assert "GROQ_API_KEY" in groq_choices
        assert "GEMINI_API_KEY" in gemini_choices

    def test_process_settings_groq_present_matches_env(self):
        # Never print the value; only compare presence to the raw file.
        import os

        raw_present = False
        env_path = ".env"
        if os.path.exists(env_path):
            for line in open(env_path, encoding="utf-8-sig").read().splitlines():
                if line.split("=", 1)[0].strip() == "GROQ_API_KEY" and "=" in line:
                    raw_present = bool(line.split("=", 1)[1].strip())
                    break
        runtime_present = bool((settings.ai_groq_api_key or "").strip())
        assert runtime_present == raw_present