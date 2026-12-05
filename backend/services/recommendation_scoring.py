"""Deterministic recommendation scoring with traceable catalog evidence."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass


CATEGORY_WEIGHTS = {
    "genres": 0.35,
    "preferred_themes": 0.35,
    "preferred_tones": 0.10,
    "pacing": 0.10,
    "desired_length": 0.10,
}
AVOID_PENALTY_POINTS = 30.0

_PACING_ALIASES = {
    "Slow": {"slow", "slower", "gradual"},
    "Moderate": {"moderate", "steady", "balanced"},
    "Fast": {"fast", "quick", "brisk", "rapid"},
}
_LENGTH_ALIASES = {
    "Short": {"short", "novella"},
    "Medium": {"medium", "average", "standard"},
    "Long": {"long", "series"},
    "Epic": {"epic", "saga"},
}


@dataclass(frozen=True)
class RecommendationScore:
    score: float
    positive_score: float
    matching_preferences: tuple[str, ...]
    matching_genres: tuple[str, ...]
    matching_evidence: tuple[str, ...]
    avoided_matches: tuple[str, ...]


def _normalize(value: str) -> str:
    return " ".join(re.findall(r"[\w]+", value.casefold(), flags=re.UNICODE))


def _values(value: object) -> list[str]:
    if isinstance(value, str):
        candidates = [value]
    elif isinstance(value, (list, tuple, set)):
        candidates = list(value)
    else:
        candidates = []
    result = []
    seen = set()
    for item in candidates:
        if not isinstance(item, str) or not item.strip():
            continue
        label = item.strip()
        key = _normalize(label)
        if key and key not in seen:
            result.append(label)
            seen.add(key)
    return result


def _metadata_names(values: object) -> list[str]:
    if not isinstance(values, (list, tuple, set)):
        return []
    return [
        value if isinstance(value, str) else name
        for value in values
        if isinstance(value, str)
        or isinstance((name := getattr(value, "name", None)), str)
    ]


def _contains_phrase(text: str, phrase: str) -> bool:
    normalized_text = _normalize(text)
    normalized_phrase = _normalize(phrase)
    return bool(normalized_phrase) and f" {normalized_phrase} " in f" {normalized_text} "


def _structured_match(category: str, preference: str, book: object) -> bool:
    if category == "genres":
        return _normalize(preference) in {
            _normalize(name) for name in _metadata_names(getattr(book, "genres", []))
        }
    if category == "preferred_themes":
        return _normalize(preference) in {
            _normalize(name) for name in _metadata_names(getattr(book, "themes", []))
        }

    field = {
        "preferred_tones": "tone",
        "pacing": "pacing",
        "desired_length": "length_category",
    }.get(category)
    value = getattr(book, field, None) if field else None
    if not isinstance(value, str) or not value.strip():
        return False
    if _normalize(value) == _normalize(preference):
        return True

    aliases = _PACING_ALIASES if category == "pacing" else None
    if category == "desired_length":
        aliases = _LENGTH_ALIASES
    if aliases:
        value_aliases = next(
            (words for label, words in aliases.items() if _normalize(label) == _normalize(value)),
            set(),
        )
        preference_words = set(_normalize(preference).split())
        return bool(value_aliases & preference_words)
    return False


def score_book(
    book: object,
    preferred_genres: object,
    reading_preferences: object,
) -> RecommendationScore:
    """Score one book from 0–100 without counting the same match twice.

    Structured metadata is checked first for each preference. Title/description
    phrase matching is used only when that specific preference has no structured
    match. Positive category weights are normalized over supplied categories;
    avoided-content matches subtract up to 30 points.
    """
    genres = _values(preferred_genres)
    preferences = reading_preferences if isinstance(reading_preferences, Mapping) else {}
    categories = {
        "genres": genres,
        "preferred_themes": _values(preferences.get("preferred_themes")),
        "preferred_tones": _values(preferences.get("preferred_tones")),
        "pacing": _values(preferences.get("pacing")),
        "desired_length": _values(preferences.get("desired_length")),
    }

    text = " ".join(
        value
        for value in (getattr(book, "title", None), getattr(book, "description", None))
        if isinstance(value, str) and value.strip()
    )
    structured_text = " ".join(
        [
            *_metadata_names(getattr(book, "genres", [])),
            *_metadata_names(getattr(book, "themes", [])),
            *_metadata_names(getattr(book, "tags", [])),
            *[
                value
                for value in (
                    getattr(book, "tone", None),
                    getattr(book, "pacing", None),
                    getattr(book, "length_category", None),
                )
                if isinstance(value, str)
            ],
        ]
    )

    avoided_preferences = _values(preferences.get("content_to_avoid"))
    searchable_text = f"{text} {structured_text}"
    avoided = [
        value for value in avoided_preferences if _contains_phrase(searchable_text, value)
    ]
    active_weight = sum(
        CATEGORY_WEIGHTS[key] for key, values in categories.items() if values
    )
    if active_weight == 0:
        return RecommendationScore(0.0, 0.0, (), (), (), tuple(avoided))

    positive_score = 0.0
    matching_preferences = []
    matching_genres = []
    evidence = []
    for category, values in categories.items():
        if not values:
            continue
        matched = 0
        for preference in values:
            if _structured_match(category, preference, book):
                source = {
                    "genres": "book genre metadata",
                    "preferred_themes": "book theme metadata",
                    "preferred_tones": "book tone metadata",
                    "pacing": "book pacing metadata",
                    "desired_length": "book length metadata",
                }[category]
            elif _contains_phrase(text, preference):
                source = "title/description fallback"
            else:
                continue

            matched += 1
            label = (
                f"preferred genre: {preference}"
                if category == "genres"
                else f"{category.replace('_', ' ')}: {preference}"
            )
            matching_preferences.append(label)
            evidence.append(f"{label} matched {source}")
            if category == "genres":
                matching_genres.append(preference)

        positive_score += (
            CATEGORY_WEIGHTS[category] / active_weight
        ) * (matched / len(values))

    penalty = (
        AVOID_PENALTY_POINTS * len(avoided) / len(avoided_preferences)
        if avoided_preferences
        else 0.0
    )
    final_score = max(0.0, min(100.0, positive_score * 100.0 - penalty))

    return RecommendationScore(
        score=round(final_score, 2),
        positive_score=round(positive_score * 100.0, 2),
        matching_preferences=tuple(matching_preferences),
        matching_genres=tuple(matching_genres),
        matching_evidence=tuple(evidence),
        avoided_matches=tuple(avoided),
    )
