"""Regression tests for provider-specific structured-output mode selection.

No network or LLM calls are made. These verify that only Groq is switched to
Instructor JSON mode while Ollama and Gemini keep the CrewAI default.
"""

from __future__ import annotations

from unittest.mock import patch

from instructor import Mode

import backend.services.llm_provider as LP
from backend.core.config import settings


class TestResolveStructuredMode:
    def test_groq_default_tools_switches_to_json(self):
        assert LP._resolve_structured_mode("groq", Mode.TOOLS) is Mode.JSON

    def test_groq_explicit_json_is_preserved(self):
        assert LP._resolve_structured_mode("groq", Mode.JSON) is Mode.JSON

    def test_ollama_keeps_tools(self):
        assert LP._resolve_structured_mode("ollama", Mode.TOOLS) is Mode.TOOLS

    def test_gemini_keeps_tools(self):
        assert LP._resolve_structured_mode("gemini", Mode.TOOLS) is Mode.TOOLS

    def test_none_provider_keeps_tools(self):
        assert LP._resolve_structured_mode(None, Mode.TOOLS) is Mode.TOOLS


class TestGroqPatchInstallation:
    def test_groq_create_llm_installs_patch_and_sets_active_provider(self):
        import instructor

        LP._PATCH_STATE["installed"] = False
        original = instructor.from_litellm
        try:
            with patch.object(settings, "ai_provider", "groq"):
                with patch.object(settings, "ai_groq_api_key", "test-key"):
                    LP.create_llm()
            assert LP._PATCH_STATE["installed"] is True
            assert instructor.from_litellm is not original
            assert LP._ACTIVE_PROVIDER["value"] == "groq"
        finally:
            instructor.from_litellm = original
            LP._PATCH_STATE["installed"] = False
            LP._ACTIVE_PROVIDER["value"] = None

    def test_ollama_does_not_install_patch(self):
        import instructor

        LP._PATCH_STATE["installed"] = False
        original = instructor.from_litellm
        try:
            with patch.object(settings, "ai_provider", "ollama"):
                LP.create_llm()
            assert LP._PATCH_STATE["installed"] is False
            assert instructor.from_litellm is original
            assert LP._ACTIVE_PROVIDER["value"] == "ollama"
        finally:
            instructor.from_litellm = original
            LP._PATCH_STATE["installed"] = False
            LP._ACTIVE_PROVIDER["value"] = None

    def test_gemini_keeps_tools_via_resolver(self):
        # Gemini construction needs an uninstalled native provider, so verify
        # the mode decision (TOOLS preserved) through the pure resolver instead.
        assert LP._resolve_structured_mode("gemini", Mode.TOOLS) is Mode.TOOLS


class TestGroqCacheBreakpointStrip:
    def test_groq_strips_cache_breakpoint_and_preserves_tools(self):
        import instructor

        LP._PATCH_STATE["installed"] = False
        original = instructor.from_litellm
        try:
            with patch.object(settings, "ai_provider", "groq"):
                with patch.object(settings, "ai_groq_api_key", "test-key"):
                    llm = LP.create_llm()
            messages = [
                {"role": "system", "content": "sys", "cache_breakpoint": True},
                {"role": "user", "content": "hi", "cache_breakpoint": True},
            ]
            params = llm._prepare_completion_params(messages, tools=[{"type": "function"}])
            assert all("cache_breakpoint" not in m for m in params["messages"])
            assert params.get("tools") == [{"type": "function"}]
        finally:
            instructor.from_litellm = original
            LP._PATCH_STATE["installed"] = False
            LP._ACTIVE_PROVIDER["value"] = None

    def test_strip_helper_is_noop_without_formatter(self):
        class _NoFormatter:
            pass

        obj = _NoFormatter()
        # Must not raise when the instance lacks the formatter method.
        LP._strip_cache_breakpoint_for_groq(obj)
        assert not hasattr(obj, "_format_messages_for_provider")

    def test_groq_json_mode_patch_still_installed(self):
        import instructor

        LP._PATCH_STATE["installed"] = False
        original = instructor.from_litellm
        try:
            with patch.object(settings, "ai_provider", "groq"):
                with patch.object(settings, "ai_groq_api_key", "test-key"):
                    LP.create_llm()
            assert LP._PATCH_STATE["installed"] is True
            assert instructor.from_litellm is not original
        finally:
            instructor.from_litellm = original
            LP._PATCH_STATE["installed"] = False
            LP._ACTIVE_PROVIDER["value"] = None