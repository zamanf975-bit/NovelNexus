"""Deterministic recommendation scoring with traceable catalog evidence."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass


_GENERIC_THEMES = {
    "family",
    "death",
    "love",
    "war",
    "power",
    "magic",
    "fantasy",
    "story",
    "life",
    "time",
    "world",
    "hero",
    "heroine",
    "protagonist",
    "character",
    "novel",
    "book",
}

CATEGORY_WEIGHTS = {
    "genres": 0.30,
    "preferred_themes": 0.40,
    "preferred_tones": 0.10,
    "pacing": 0.10,
    "desired_length": 0.10,
}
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


from backend.services.query_preferences import normalize_exclusion_term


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


# Genre/tag aliases: an explicit exclusion of the key term also excludes
# candidates only demonstrably tagged with a well-known alias of it.
_AVOID_ALIASES: dict[str, tuple[str, ...]] = {
    # Guarded morphological family: exact-token forms only (no substring or
    # generic stemming), so "culture"/"agriculture" never match while
    # "cultivating power" (Cradle) matches a cultivation exclusion.
    "cultivation": (
        "cultivation",
        "cultivate",
        "cultivates",
        "cultivating",
        "cultivated",
        "cultivator",
        "cultivators",
        "xianxia",
        "wuxia",
    ),
    "harem": (
        "harem",
        "harems",
        "reverse harem",
    ),
    "female protagonist": (
        "female protagonist",
        "female lead",
        "female main character",
    ),
    "male protagonist": (
        "male protagonist",
        "male lead",
        "male main character",
    ),
}

# Symmetric families: excluding any one form (e.g. "xianxia" or "cultivating")
# applies the whole family, not just that literal form.
_ALIAS_FAMILY: dict[str, tuple[str, ...]] = {
    form: forms for forms in _AVOID_ALIASES.values() for form in forms
}

_NEGATION_TOKENS = {"no", "not", "without", "never", "non", "avoid", "avoids", "avoiding"}


def _phrase_present_non_negated(normalized_text: str, normalized_phrase: str) -> bool:
    """True if phrase occurs other than as an explicitly negated mention."""
    if not normalized_phrase:
        return False
    text_tokens = normalized_text.split()
    phrase_tokens = normalized_phrase.split()
    width = len(phrase_tokens)
    for start in range(len(text_tokens) - width + 1):
        if text_tokens[start : start + width] != phrase_tokens:
            continue
        window_before = text_tokens[max(0, start - 3) : start]
        if any(token in _NEGATION_TOKENS for token in window_before):
            continue
        after = start + width
        if after < len(text_tokens) and text_tokens[after] == "free":
            continue
        return True
    return False


def _avoided_matches(searchable_text: str, avoided_preferences: list[str]) -> list[str]:
    """Return avoided terms demonstrably present (aliases expanded, negations ignored).

    Values are normalized first (instruction verbs stripped, so a stored
    "exclude cultivation" still excludes cultivation) and matched in
    singular/plural variants so "harems" also counts as harem evidence.
    """
    normalized_text = _normalize(searchable_text)
    matched: list[str] = []
    for value in avoided_preferences:
        term = normalize_exclusion_term(value)
        if not term or term in matched:
            continue
        key = _normalize(term)
        phrases = set(_ALIAS_FAMILY.get(key, _AVOID_ALIASES.get(key, (key,))))
        for phrase in list(phrases):
            tokens = phrase.split()
            if tokens:
                if tokens[-1].endswith("s") and len(tokens[-1]) > 3:
                    phrases.add(" ".join([*tokens[:-1], tokens[-1][:-1]]))
                else:
                    phrases.add(" ".join([*tokens[:-1], tokens[-1] + "s"]))
        if any(_phrase_present_non_negated(normalized_text, phrase) for phrase in phrases):
            matched.append(term)
    return matched


def _structured_match(category: str, preference: str, book: object) -> bool:
    if category == "genres":
        if _normalize(preference) in {
            _normalize(name) for name in _metadata_names(getattr(book, "genres", []))
        }:
            return True
        # Phase L2.6 genre policy: "Progression Fantasy" is a first-class
        # genre, but no current catalog record carries it. At match time
        # only (never assignment), the preference also resolves through
        # explicit equivalents: the legacy "Progression" genre row, or the
        # conjunction of two verified signals (Cultivation theme AND the
        # power-cultivation tag, both derived from an explicit power-system
        # mechanic). Either signal alone, and vague genre labels alone,
        # never suffice; the hard cultivation exclusion is unaffected.
        return (
            _normalize(preference) == "progression fantasy"
            and _progression_fantasy_equivalent(book)
        )
    if category == "preferred_themes":
        # Alias-aware (confirmed equivalents only, e.g. "magic school" ~
        # "magic academy"; see backend.services.theme_aliases). Unrelated
        # concepts are never merged. Verified catalog metadata (book_details
        # + reserved-prefix tags) is then consulted (Phase L2.5).
        from backend.services.theme_aliases import themes_match

        if themes_match(preference, _metadata_names(getattr(book, "themes", []))):
            return True
        return _metadata_match_source(preference, book) is not None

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


def _progression_fantasy_equivalent(book: object) -> bool:
    """Verified-evidence equivalence for the Progression Fantasy genre (L2.6).

    True when the book carries the legacy ``Progression`` genre, or both the
    ``Cultivation`` theme and the ``power-cultivation`` tag (each derived from
    an explicitly verified power-system mechanic). Never inferred from a
    vague genre label or a single signal.
    """
    genre_names = {_normalize(n) for n in _metadata_names(getattr(book, "genres", []))}
    if "progression" in genre_names:
        return True
    theme_names = {_normalize(n) for n in _metadata_names(getattr(book, "themes", []))}
    tag_names = {_normalize(n) for n in _metadata_names(getattr(book, "tags", []))}
    return "cultivation" in theme_names and "power cultivation" in tag_names


# --- Verified catalog metadata (Phase L2.5) ---------------------------------
# ``book_details`` is authoritative for its typed fields; reserved-prefix tags
# are compatible searchable signals for the same facts. Matching is boolean
# per preference, so a fact present in both the tag and the details row is
# counted exactly once, with the authoritative source named in the evidence.
# "unknown"/NULL values are missing evidence: never a positive or negative
# match, and never inferred from author/title/genre/cover.

def _known_detail_value(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or text.casefold() == "unknown":
        return None
    return text


def _detail_value(book: object, field: str) -> str | None:
    details = getattr(book, "details", None)
    if details is None:
        return None
    value = details.get(field) if isinstance(details, Mapping) else getattr(details, field, None)
    return _known_detail_value(value)


_PROTAGONIST_GENDER_PREFERENCES = {
    "male protagonist": "male",
    "male lead": "male",
    "male main character": "male",
    ("strong male protagonist"): "male",
    ("strong male lead"): "male",
    ("male mc"): "male",
    "female protagonist": "female",
    "female lead": "female",
    "female main character": "female",
    "ensemble protagonist": "ensemble",
    "ensemble lead": "ensemble",
    "ensemble cast": "ensemble",
    "ensemble": "ensemble",
}
_PLATFORM_PREFERENCES = {"royal road", "platform royal road", "on royal road"}
_STATUS_PREFERENCES = {
    "ongoing": "ongoing",
    "completed": "completed",
    "complete": "completed",
    "finished": "completed",
}
# Ability acquisition mechanism tags: distinct concepts that must not collapse
# into one another. Each maps a query theme value to the verified tag that
# catalog records may carry.
_ABILITY_ACQUISITION_TAGS = {
    "ability theft": "ability-theft",
    "ability theft by killing": "ability-theft-by-killing",
    "ability copying": "ability-copying",
    "ability absorption": "ability-absorption",
    "ability inheritance": "ability-inheritance",
}
_POWER_TAG_PREFERENCES = {
    "time loop": "power time loop",
    "time loops": "power time loop",
    ("litrpg"): "power litrpg",
    ("system"): "power system",
    ("cultivation"): "power cultivation",
}
_POWER_TAG_PHRASES = {
    "power time loop": "time loop",
    "power litrpg": "litrpg",
    "power system": "system",
    "power cultivation": "cultivation",
}


def _metadata_match_source(preference: str, book: object) -> str | None:
    """Evidence source label if verified catalog metadata matches, else None."""
    key = _normalize(preference)
    tag_names = {_normalize(name) for name in _metadata_names(getattr(book, "tags", []))}

    gender = _PROTAGONIST_GENDER_PREFERENCES.get(key)
    if gender:
        if (_detail_value(book, "protagonist_gender") or "").casefold() == gender:
            return "book protagonist metadata (book_details)"
        if f"protagonist {gender}" in tag_names:
            return "book protagonist tag metadata"

    if key in _PLATFORM_PREFERENCES:
        if (_detail_value(book, "platform") or "").casefold() == "royal road":
            return "book platform metadata (book_details)"
        if "platform royal road" in tag_names:
            return "book platform tag metadata"

    status = _STATUS_PREFERENCES.get(key)
    if status and (_detail_value(book, "publication_status") or "").casefold() == status:
        return "book publication status metadata (book_details)"

    power_system = _detail_value(book, "power_system")
    if power_system and _contains_phrase(power_system, preference):
        return "book power-system metadata (book_details)"
    power_tag = _POWER_TAG_PREFERENCES.get(key)
    if power_tag and power_tag in tag_names:
        return "book power-system tag metadata"

    # Ability acquisition mechanism matching: distinct concepts resolved
    # against verified tags so "steal by killing" does not match "copy
    # abilities" or a plain leveling system.
    acquisition_tag = _ABILITY_ACQUISITION_TAGS.get(key)
    if acquisition_tag and acquisition_tag in tag_names:
        return "book ability-acquisition tag metadata"

    # Power progression / mystery / presence preferences resolved against
    # tags and power-system text.
    progression_tags = {
        "power progression": "power-progression",
        "potion crafting": "potion-crafting",
        "ritual magic": "ritual-magic",
        "rank system": "rank-system",
        "mystery": "mystery",
        "hidden history": "hidden-history",
        "secret organization": "secret-organization",
        "aura": "aura",
        "charisma": "charisma",
        "authority": "authority",
        "dominance": "dominance",
        "leadership": "leadership",
    }
    progression_tag = progression_tags.get(key)
    if progression_tag and progression_tag in tag_names:
        return f"book {key} tag metadata"

    if power_system and _contains_phrase(power_system, preference):
        return "book power-system metadata (book_details)"
    characteristics = _detail_value(book, "protagonist_characteristics")
    if characteristics and _contains_phrase(characteristics, preference):
        return "book protagonist characteristics metadata (book_details)"
    return None


def _structured_match_source(category: str, preference: str, book: object) -> str | None:
    """Like ``_structured_match`` but returns the evidence source label."""
    if category == "genres":
        genre_names = {_normalize(n) for n in _metadata_names(getattr(book, "genres", []))}
        if _normalize(preference) in genre_names:
            return "book genre metadata"
        if _normalize(preference) == "progression fantasy" and _progression_fantasy_equivalent(book):
            return "book genre-equivalence metadata (verified progression evidence)"
        return None
    if category == "preferred_themes":
        from backend.services.theme_aliases import themes_match

        if themes_match(preference, _metadata_names(getattr(book, "themes", []))):
            return "book theme metadata"
        return _metadata_match_source(preference, book)
    if _structured_match(category, preference, book):
        return {
            "genres": "book genre metadata",
            "preferred_tones": "book tone metadata",
            "pacing": "book pacing metadata",
            "desired_length": "book length metadata",
        }[category]
    return None


def _details_searchable_phrases(book: object) -> list[str]:
    """Verified metadata phrases included in hard-avoid searchable text.

    Only known (non-"unknown") values contribute, so exclusions such as
    "avoid male protagonist" or "avoid time loop" bind to verified metadata
    exactly as they bind to themes/tags, and contradictory soft+hard
    constraints resolve in favor of the hard constraint (checked first).
    """
    phrases: list[str] = []
    gender = _detail_value(book, "protagonist_gender")
    if gender:
        phrases.append(f"{gender} protagonist")
        phrases.append(f"{gender} lead")
    for field in ("protagonist_characteristics", "power_system", "platform", "publication_status"):
        value = _detail_value(book, field)
        if value:
            phrases.append(value)
    for name in _metadata_names(getattr(book, "tags", [])):
        key = _normalize(name)
        if key.startswith("protagonist "):
            phrases.append(f"{key.split(' ', 1)[1]} protagonist")
        elif key in _POWER_TAG_PHRASES:
            phrases.append(_POWER_TAG_PHRASES[key])
        elif key in {
            "ability-theft", "ability-theft-by-killing", "ability-copying",
            "ability-absorption", "ability-inheritance",
        }:
            phrases.append(key.replace("-", " "))
    return phrases


def score_book(
    book: object,
    preferred_genres: object,
    reading_preferences: object,
) -> RecommendationScore:
    """Score one book from 0–100 without counting the same match twice.

    Structured metadata is checked first for each preference. Title/description
    phrase matching is used only when that specific preference has no structured
    match. Positive category weights are normalized over supplied categories.
    Avoided-content matches are hard constraints: a violating candidate scores
    0 and must be excluded by callers, never merely penalized.
    """
    genres = _values(preferred_genres)
    preferences = reading_preferences if isinstance(reading_preferences, Mapping) else {}
    # Filter generic themes from preferred_themes
    raw_themes = _values(preferences.get("preferred_themes"))
    filtered_themes = [t for t in raw_themes if _normalize(t) not in _GENERIC_THEMES]
    categories = {
        "genres": genres,
        "preferred_themes": filtered_themes,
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
            *_details_searchable_phrases(book),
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
    avoided = _avoided_matches(searchable_text, avoided_preferences)
    # Hard constraint: any avoided-content match rejects the candidate entirely.
    # Points are never subtracted from a violating candidate; it is removed.
    if avoided:
        return RecommendationScore(
            score=0.0,
            positive_score=0.0,
            matching_preferences=(),
            matching_genres=(),
            matching_evidence=(),
            avoided_matches=tuple(avoided),
        )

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
        # Weighted matched count: structured metadata matches count 1.0,
        # title/description fallback matches count only 0.25 so generic
        # keyword coincidences in prose cannot outrank real structured
        # metadata (e.g. a classic that mentions "power" in its blurb).
        matched = 0.0
        for preference in values:
            source = _structured_match_source(category, preference, book)
            if source is None:
                if _contains_phrase(text, preference):
                    source = "title/description fallback"
                else:
                    continue

            weight = 1.0 if source != "title/description fallback" else 0.0
            matched += weight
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

    return RecommendationScore(
        score=round(positive_score * 100.0, 2),
        positive_score=round(positive_score * 100.0, 2),
        matching_preferences=tuple(matching_preferences),
        matching_genres=tuple(matching_genres),
        matching_evidence=tuple(evidence),
        avoided_matches=tuple(avoided),
    )


# ---------------------------------------------------------------------------
# Evidence-based scoring for externally discovered candidates
# ---------------------------------------------------------------------------

# Required scoring model weights (must sum to 1.0).
EXTERNAL_CATEGORY_WEIGHTS = {
    "premise_mechanic": 0.30,
    "protagonist": 0.20,
    "writing_storytelling": 0.20,
    "themes_atmosphere": 0.15,
    "pacing_character": 0.15,
}


def _check_hard_constraints(
    candidate: object,
    reading_preferences: dict,
) -> tuple[bool, list[str]]:
    """Return (passes, violated_constraints).

    A candidate that matches any content_to_avoid phrase in its title,
    premise, description, protagonist, tags, genres, or extracted content
    fails hard constraints. Extracted content is searched in full, not only
    via the truncated premise snippet.
    """
    avoided = _values(reading_preferences.get("content_to_avoid"))
    if not avoided:
        return True, []

    text_parts = []
    for attr in (
        "title",
        "premise",
        "description",
        "protagonist",
        "tags",
        "genres",
        "extracted_content",
    ):
        value = getattr(candidate, attr, None)
        if isinstance(value, str):
            text_parts.append(value)
        elif isinstance(value, (list, tuple)):
            text_parts.extend([str(v) for v in value])
    searchable = " ".join(text_parts)

    violated = _avoided_matches(searchable, avoided)
    return len(violated) == 0, violated


def score_external_candidate(
    candidate: object,
    preferred_genres: list[str],
    reading_preferences: dict,
) -> RecommendationScore:
    """Score an externally discovered candidate using the evidence-based model.

    Weights:
        Core premise and mechanic match: 30%
        Protagonist match: 20%
        Writing/storytelling indicators: 20%
        Themes and atmosphere: 15%
        Pacing and character development: 15%

    Hard constraints (content_to_avoid) are applied before scoring.
    """
    passes, violated = _check_hard_constraints(candidate, reading_preferences)
    if not passes:
        return RecommendationScore(
            score=0.0,
            positive_score=0.0,
            matching_preferences=(),
            matching_genres=(),
            matching_evidence=(),
            avoided_matches=tuple(violated),
        )

    # Insufficient evidence is not "does not violate": without any premise or
    # description there is nothing to verify exclusions or relevance against,
    # so the candidate scores 0 and must not be presented as a match.
    _premise_text = getattr(candidate, "premise", None) or ""
    _description_text = getattr(candidate, "description", None) or ""
    if not _premise_text.strip() and not _description_text.strip():
        return RecommendationScore(
            score=0.0,
            positive_score=0.0,
            matching_preferences=(),
            matching_genres=(),
            matching_evidence=("insufficient evidence: no description or premise",),
            avoided_matches=(),
        )

    # ``violated`` is necessarily empty here: hard-constraint failures returned 0 above.

    premise = getattr(candidate, "premise", None) or getattr(candidate, "description", None) or ""
    protagonist = getattr(candidate, "protagonist", None) or ""
    tags = getattr(candidate, "tags", []) or []
    genres = getattr(candidate, "genres", []) or []
    publication_info = getattr(candidate, "publication_info", None) or ""

    # --- Premise and mechanic match (30%) ---
    premise_mechanic_score = 0.0
    premise_evidence = []
    premise_text = premise + " " + " ".join(tags)
    matched_genre_names: list[str] = []
    if preferred_genres:
        # Match preferred genres against candidate's declared genres AND premise text.
        genre_matches = [
            g for g in preferred_genres
            if g in genres or _contains_phrase(premise_text, g)
        ]
        matched_genre_names = list(genre_matches)
        if genre_matches:
            premise_mechanic_score += 0.15
            premise_evidence.append(f"genre match: {', '.join(genre_matches)}")
    # Mechanic/theme keywords in premise
    mechanic_terms = ["level", "system", "progression", "cultivation", "litrpg",
                      "game", "magic", "ability", "power", "skill", "class", "rank"]
    found_mechanics = [t for t in mechanic_terms if _contains_phrase(premise, t)]
    if found_mechanics:
        premise_mechanic_score += 0.15
        premise_evidence.append(f"mechanic match: {', '.join(found_mechanics)}")

    # --- Protagonist match (20%) ---
    protagonist_score = 0.0
    protagonist_evidence = []
    preferred_tones = _values(reading_preferences.get("preferred_tones"))
    if protagonist:
        protagonist_score += 0.10
        protagonist_evidence.append("protagonist identified")
    if preferred_tones and protagonist:
        tone_match = [t for t in preferred_tones if _contains_phrase(premise, t)]
        if tone_match:
            protagonist_score += 0.10
            protagonist_evidence.append(f"tone match: {', '.join(tone_match)}")

    # --- Writing/storytelling indicators (20%) ---
    writing_score = 0.0
    writing_evidence = []
    if len(premise) > 100:
        writing_score += 0.10
        writing_evidence.append("substantial premise description")
    if publication_info:
        writing_score += 0.05
        writing_evidence.append(f"publication status: {publication_info}")
    if extracted_content_len := len(getattr(candidate, "extracted_content", "") or ""):
        if extracted_content_len > 500:
            writing_score += 0.05
            writing_evidence.append("full page content extracted")

    # --- Themes and atmosphere (15%) ---
    themes_score = 0.0
    themes_evidence = []
    preferred_themes = _values(reading_preferences.get("preferred_themes"))
    if preferred_themes:
        matched_themes = [t for t in preferred_themes if _contains_phrase(premise, t)]
        if matched_themes:
            themes_score += 0.15
            themes_evidence.append(f"theme match: {', '.join(matched_themes)}")

    # --- Pacing and character development (15%) ---
    pacing_score = 0.0
    pacing_evidence = []
    pacing_pref = _values(reading_preferences.get("pacing"))
    if pacing_pref:
        # Check if pacing info is available
        if getattr(candidate, "pacing", None):
            pacing_score += 0.075
            pacing_evidence.append("pacing metadata available")
        # Character development indicators in premise
        char_terms = ["grow", "develop", "learn", "train", "become", "journey"]
        found_char = [t for t in char_terms if _contains_phrase(premise, t)]
        if found_char:
            pacing_score += 0.075
            pacing_evidence.append(f"character development: {', '.join(found_char)}")

    positive_score = (
        premise_mechanic_score
        + protagonist_score
        + writing_score
        + themes_score
        + pacing_score
    ) * 100.0

    final_score = max(0.0, min(100.0, positive_score))

    all_evidence = (
        premise_evidence
        + protagonist_evidence
        + writing_evidence
        + themes_evidence
        + pacing_evidence
    )

    return RecommendationScore(
        score=round(final_score, 2),
        positive_score=round(positive_score, 2),
        matching_preferences=tuple(
            e.split(": ")[-1] if ": " in e else e for e in all_evidence
        ),
        matching_genres=tuple(matched_genre_names),
        matching_evidence=tuple(all_evidence),
        avoided_matches=tuple(violated),
    )
