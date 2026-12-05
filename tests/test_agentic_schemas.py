"""Offline regression tests for Crew 1 structured-output schemas.

No external API or LLM calls are made. These lock in the current validation
constraints (extra="forbid", list types, max lengths, integer book_ids).
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.services.agentic_discovery_service import (
    CandidateSelection,
    ExtractedPreferences,
)


class TestExtractedPreferences:
    def test_valid_empty_payload(self):
        parsed = ExtractedPreferences()
        assert parsed.genres == []
        assert parsed.content_to_avoid == []

    def test_valid_representative_payload(self):
        parsed = ExtractedPreferences.model_validate(
            {
                "genres": ["Fantasy", "Progression"],
                "preferred_themes": ["academy"],
                "preferred_tones": ["clever"],
                "pacing": ["fast"],
                "desired_length": ["medium"],
                "content_to_avoid": ["romance"],
            }
        )
        assert parsed.genres == ["Fantasy", "Progression"]
        assert parsed.pacing == ["fast"]

    def test_unexpected_extra_field_is_rejected(self):
        with pytest.raises(ValidationError):
            ExtractedPreferences.model_validate(
                {"genres": ["Fantasy"], "unexpected": "value"}
            )

    def test_invalid_field_type_is_rejected(self):
        with pytest.raises(ValidationError):
            ExtractedPreferences.model_validate({"genres": "not-a-list"})

    def test_max_length_violation_is_rejected(self):
        with pytest.raises(ValidationError):
            ExtractedPreferences.model_validate({"genres": [f"g{i}" for i in range(21)]})


class TestCandidateSelection:
    def test_valid_empty_payload(self):
        parsed = CandidateSelection()
        assert parsed.book_ids == []

    def test_valid_representative_payload(self):
        parsed = CandidateSelection.model_validate({"book_ids": [1, 2, 3]})
        assert parsed.book_ids == [1, 2, 3]

    def test_unexpected_extra_field_is_rejected(self):
        with pytest.raises(ValidationError):
            CandidateSelection.model_validate({"book_ids": [1], "extra": True})

    def test_invalid_book_id_value_is_rejected(self):
        with pytest.raises(ValidationError):
            CandidateSelection.model_validate({"book_ids": ["not-an-int"]})

    def test_invalid_field_type_is_rejected(self):
        with pytest.raises(ValidationError):
            CandidateSelection.model_validate({"book_ids": "1,2,3"})

    def test_max_length_violation_is_rejected(self):
        with pytest.raises(ValidationError):
            CandidateSelection.model_validate({"book_ids": list(range(1, 52))})