"""Deterministic natural-language hard-exclusion extraction and normalization.

This is the shared floor every recommendation workflow uses: exclusions stated
in the current query are extracted here, before any retrieval, so they apply
identically to agentic, semantic, deterministic, and fallback paths and do
not depend on the local catalog being non-empty or on LLM structured output
being perfect. The LLM preference-extraction path still contributes soft
preferences; its `content_to_avoid` values pass through the same normalization.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence


def _normalize_phrase(value: str) -> str:
    return " ".join(re.findall(r"[\w]+", value.casefold(), flags=re.UNICODE))


def _singularize_last(tokens: list[str]) -> list[str]:
    if tokens:
        last = tokens[-1]
        if len(last) > 3 and last.endswith("s") and not last.endswith("ss"):
            tokens[-1] = last[:-1]
    return tokens


# Instruction prefixes stripped from exclusion values, longest first. Applied
# to normalized text, so apostrophes are already gone ("don't" -> "don t").
_PREFIXES = (
    "i don t want",
    "i do not want",
    "don t want",
    "do not want",
    "excluding",
    "exclude",
    "avoiding",
    "avoid",
    "without",
    "never",
    "no more",
    "no",
    "not",
    "non",
)

_ARTICLES = {"a", "an", "the", "any"}

# Single generic nouns that carry no exclusion meaning on their own; treating
# them as avoid terms would reject nearly every candidate.
_GENERIC_SINGLETONS = {"book", "novel", "story", "one", "anything", "everything"}


def normalize_exclusion_term(value: object) -> str | None:
    """Reduce one raw avoid value to a bare content term, or None.

    Strips instruction verbs/negation syntax ("exclude cultivation" ->
    "cultivation", "no harem" -> "harem"), a trailing "free" ("harem-free" ->
    "harem"), a trailing "only", leading articles, and pluralizes the last
    token to singular ("female protagonists" -> "female protagonist").
    """
    if not isinstance(value, str) or not value.strip():
        return None
    text = _normalize_phrase(value)
    if not text:
        return None

    changed = True
    while changed:
        changed = False
        for prefix in _PREFIXES:
            if text == prefix:
                return None
            if text.startswith(prefix + " "):
                text = text[len(prefix) + 1 :].lstrip()
                changed = True
                break

    tokens = text.split()
    while tokens and tokens[0] in _ARTICLES:
        tokens.pop(0)
    if tokens and tokens[-1] == "free" and len(tokens) > 1:
        tokens.pop()
    if tokens and tokens[-1] == "only" and len(tokens) > 1:
        tokens.pop()
    while tokens and tokens[0] in _ARTICLES:
        tokens.pop(0)
    if not tokens:
        return None

    tokens = _singularize_last(tokens)
    term = " ".join(tokens)
    if term in _GENERIC_SINGLETONS:
        return None
    return term


def merge_content_to_avoid(*value_lists: Iterable[object] | None) -> list[str]:
    """Union of avoid lists with every term normalized and deduplicated."""
    merged: list[str] = []
    seen: set[str] = set()
    for values in value_lists:
        if not values:
            continue
        if isinstance(values, str):
            values = [values]
        for value in values:
            term = normalize_exclusion_term(value)
            if term and term not in seen:
                seen.add(term)
                merged.append(term)
    return merged


# Verb phrases that introduce an exclusion, as token sequences in normalized
# (word/comma) token streams, longest first.
_EXCLUSION_VERB_SEQUENCES = (
    ("i", "don", "t", "want"),
    ("i", "do", "not", "want"),
    ("don", "t", "want"),
    ("do", "not", "want"),
    ("excluding",),
    ("exclude",),
    ("avoiding",),
    ("avoid",),
    ("without",),
    ("never",),
    ("non",),
    ("no",),
    ("not",),
)
_VERB_TOKENS = {
    "exclude", "excluding", "avoid", "avoiding", "without", "never", "non", "no", "not",
}
# Tokens that end a captured noun phrase.
_NP_STOP_TOKENS = {
    "and",
    "or",
    "but",
    "with",
    "featuring",
    "starring",
    "about",
    "while",
    "who",
    "that",
    "set",
    "in",
    "on",
    "to",
    "for",
    "where",
    "when",
    "tell",
    "give",
    "show",
    "find",
    "recommend",
    "please",
    "novel",
    "novels",
    "book",
    "books",
    "story",
    "stories",
    "one",
} | _VERB_TOKENS
_MAX_NP_TOKENS = 4

_PROTAGONIST_ONLY_RE = re.compile(
    r"\b(male|female) (?:protagonist|lead|main character) only\b"
    r"|\bonly (male|female) (?:protagonist|lead|main character)\b"
)


def _capture_noun_phrases(tokens: list[str], start: int) -> list[str]:
    """Capture 1+ noun phrases after an exclusion verb.

    Commas and "and" separate list items ("exclude cultivation, harem, and
    generic protagonists"); capture stops at stop-words, verbs, or 4 tokens.
    """
    phrases: list[str] = []
    index = start
    while index < len(tokens):
        phrase_tokens: list[str] = []
        while index < len(tokens) and len(phrase_tokens) < _MAX_NP_TOKENS:
            token = tokens[index]
            if token in _NP_STOP_TOKENS or token == ",":
                break
            phrase_tokens.append(token)
            index += 1
        term = normalize_exclusion_term(" ".join(phrase_tokens)) if phrase_tokens else None
        if term:
            phrases.append(term)
        # Comma or conjunction ("and"/"or") separates list items; skip it and continue.
        if index < len(tokens) and tokens[index] in {",", "and", "or"}:
            index += 1
            if index < len(tokens) and tokens[index] == "and":
                index += 1
            if index < len(tokens) and tokens[index] == "or":
                index += 1
            if (
                index < len(tokens)
                and tokens[index] not in _NP_STOP_TOKENS
                and tokens[index] != ","
            ):
                continue
        break
    return phrases


def extract_query_exclusions(query: str) -> list[str]:
    """Extract normalized hard exclusions stated in a natural-language query.

    Deterministic and retrieval-independent. Supports "..exclude X and Y",
    "no X", "don't want X", "avoid X", "X-free", and protagonist-only
    constraints ("male protagonist only" -> excludes "female protagonist").
    Returns bare content terms (verb/negation syntax stripped).
    """
    if not isinstance(query, str) or not query.strip():
        return []
    normalized = _normalize_phrase(query)
    tokens = re.findall(r"[\w]+|,", query.casefold(), flags=re.UNICODE)
    terms: list[str] = []
    seen: set[str] = set()

    def _add(term: str | None) -> None:
        if term and term not in seen:
            seen.add(term)
            terms.append(term)

    # "X-free" / "female protagonist free" (normalized hyphen -> space).
    for match in re.finditer(r"\b(female|male) (\w+) free\b", normalized):
        _add(normalize_exclusion_term(f"{match.group(1)} {match.group(2)}"))
    for match in re.finditer(r"\b(\w+) free\b", normalized):
        _add(normalize_exclusion_term(match.group(1)))

    # "male protagonist only" / "only a female lead" -> exclude the opposite.
    for match in _PROTAGONIST_ONLY_RE.finditer(normalized):
        gender = match.group(1) or match.group(2)
        _add("female protagonist" if gender == "male" else "male protagonist")

    # Verb-introduced exclusions: "exclude cultivation and harem", "no harem".
    index = 0
    while index < len(tokens):
        matched_len = 0
        for sequence in _EXCLUSION_VERB_SEQUENCES:
            width = len(sequence)
            if tuple(tokens[index : index + width]) == sequence:
                matched_len = width
                break
        if matched_len:
            for term in _capture_noun_phrases(tokens, index + matched_len):
                _add(term)
            index += matched_len
        else:
            index += 1

    return terms


def with_query_exclusions(
    reading_preferences: dict | None, query: str
) -> dict:
    """Return preferences with current-query exclusions merged in (normalized)."""
    preferences = dict(reading_preferences or {})
    preferences["content_to_avoid"] = merge_content_to_avoid(
        preferences.get("content_to_avoid"), extract_query_exclusions(query)
    )
    return preferences


# --- Deterministic soft-preference extraction (for query-aware fallback) ---
# Fixed lexicon, matched as whole phrases in the normalized query. Values are
# ordinary scoring preference strings: they only ever *score* a candidate
# when the candidate's own genres/themes/text actually contain them.
_GENRE_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("science fiction", "Science Fiction"),
    ("sci fi", "Science Fiction"),
    ("urban fantasy", "Urban Fantasy"),
    ("epic fantasy", "Epic Fantasy"),
    ("dark fantasy", "Dark Fantasy"),
    ("cozy fantasy", "Cozy Fantasy"),
    ("progression fantasy", "Progression Fantasy"),
    ("historical fantasy", "Historical Fantasy"),
    ("litrpg", "LitRPG"),
    ("fantasy", "Fantasy"),
    ("romance", "Romance"),
    ("mystery", "Mystery"),
    ("horror", "Horror"),
    ("thriller", "Thriller"),
    ("comedy", "Comedy"),
    ("adventure", "Adventure"),
    ("historical", "Historical"),
    ("dystopian", "Dystopian"),
    ("xianxia", "Xianxia"),
    ("wuxia", "Wuxia"),
    ("western", "Western"),
    ("action", "Action"),
)

# (query phrase, scoring theme value); phrases are matched literally.
# Phase L2.5 additions at the end: protagonist/platform/status/power phrases
# that the scorer resolves against verified book_details/tags metadata.
_THEME_PHRASES: tuple[tuple[str, str], ...] = (
    # --- Ability acquisition mechanisms (distinct, non-identical concepts) ---
    ("ability theft", "ability theft"),
    ("steal abilities", "ability theft"),
    ("steals abilities", "ability theft"),
    ("stolen abilities", "ability theft"),
    ("steal power", "ability theft"),
    ("power stealing", "ability theft"),
    ("steal skills", "ability theft"),
    ("kill to gain", "ability theft by killing"),
    ("killing to acquire", "ability theft by killing"),
    ("kill for power", "ability theft by killing"),
    ("kill enemies", "ability theft by killing"),
    ("murder to acquire", "ability theft by killing"),
    ("steal by killing", "ability theft by killing"),
    # Ability copying / mimicry (distinct from theft: no killing required)
    ("ability copying", "ability copying"),
    ("copy abilities", "ability copying"),
    ("copies abilities", "ability copying"),
    ("mimic powers", "ability copying"),
    ("mimicking abilities", "ability copying"),
    ("mimicry", "ability copying"),
    # Ability absorption (distinct from theft: internalize, not take)
    ("ability absorption", "ability absorption"),
    ("absorb abilities", "ability absorption"),
    ("absorbing powers", "ability absorption"),
    ("absorb powers", "ability absorption"),
    ("absorb skills", "ability absorption"),
    ("power absorption", "ability absorption"),
    ("internalize powers", "ability absorption"),
    # Ability inheritance (distinct: passed down, not taken)
    ("ability inheritance", "ability inheritance"),
    ("inherit abilities", "ability inheritance"),
    ("inherited powers", "ability inheritance"),
    ("passed down abilities", "ability inheritance"),
    ("inherited abilities", "ability inheritance"),
    # --- Protagonist gender / role ---
    ("male protagonist", "male protagonist"),
    ("male lead", "male protagonist"),
    ("male main character", "male protagonist"),
    ("male human protagonist", "male protagonist"),
    ("human male protagonist", "male protagonist"),
    ("strong male protagonist", "male protagonist"),
    ("strong male lead", "male protagonist"),
    ("male mc", "male protagonist"),
    ("female protagonist", "female protagonist"),
    ("female lead", "female protagonist"),
    ("female main character", "female protagonist"),
    ("female human protagonist", "female protagonist"),
    ("human female protagonist", "female protagonist"),
    ("ensemble cast", "ensemble"),
    ("ensemble protagonist", "ensemble"),
    # --- Power progression and advancement systems ---
    ("progression", "progression"),
    ("power progression", "power progression"),
    ("leveling", "power progression"),
    ("level system", "power progression"),
    ("rank system", "power progression"),
    ("cultivation system", "power progression"),
    ("power system", "power system"),
    ("advancement", "power progression"),
    ("structured progression", "power progression"),
    # --- Sequences, potions, rituals, ranks ---
    ("potions", "potion crafting"),
    ("potion crafting", "potion crafting"),
    ("rituals", "ritual magic"),
    ("ritual magic", "ritual magic"),
    ("ranks", "rank system"),
    ("tier system", "rank system"),
    ("rank system", "rank system"),
    # --- Mystery, conspiracy, hidden history, secret organizations ---
    ("mystery", "mystery"),
    ("conspiracy", "conspiracy"),
    ("hidden history", "hidden history"),
    ("secret organization", "secret organization"),
    ("secret society", "secret organization"),
    # --- Aura, charisma, authority, dominance, leadership ---
    ("aura", "aura"),
    ("charisma", "charisma"),
    ("authority", "authority"),
    ("dominance", "dominance"),
    ("leadership", "leadership"),
    ("commanding presence", "authority"),
    # --- Existing themes (kept) ---
    ("found family", "found family"),
    ("kingdom building", "kingdom building"),
    ("time travel", "time travel"),
    ("academy", "academy"),
    ("political", "political"),
    ("dungeon", "dungeon"),
    ("dragons", "dragons"),
    ("dragon", "dragons"),
    ("magic", "magic"),
    ("revenge", "revenge"),
    ("survival", "survival"),
    ("crafting", "crafting"),
    ("overpowered", "overpowered"),
    ("system", "system"),
    ("time loop", "time loops"),
    ("time loops", "time loops"),
    ("royal road", "royal road"),
    ("ongoing", "ongoing"),
)


def _contains_whole_phrase(normalized_text: str, phrase: str) -> bool:
    return f" {phrase} " in f" {normalized_text} "


def extract_query_positive_preferences(query: str) -> dict:
    """Extract reliable soft preferences (genres/themes) stated in the query.

    Deterministic lexicon matching for the fallback path: an empty saved
    profile no longer makes deterministic ranking useless, because genre/
    theme words the user actually typed become scoring preferences. Nothing
    is invented for books; scoring still requires real candidate evidence.
    """
    if not isinstance(query, str) or not query.strip():
        return {"preferred_genres": [], "reading_preferences": {}}
    normalized = _normalize_phrase(query)
    # A term the user explicitly excludes must not also become a positive
    # preference: "no romance" must not boost romance novels, even though
    # "romance" is a recognized genre keyword.
    exclusions = {exclusion.casefold() for exclusion in extract_query_exclusions(query)}

    def _conflicts(value: str) -> bool:
        folded = value.casefold()
        # Use word-boundary matching so "male protagonist" does not falsely
        # conflict with "female protagonist" (where "male" is a substring of
        # "female"). A conflict requires the full exclusion term to match on
        # word boundaries, or the value to be a substring on word boundaries.
        for exclusion in exclusions:
            if exclusion == folded:
                return True
            if re.search(rf"\b{re.escape(exclusion)}\b", folded):
                return True
            if re.search(rf"\b{re.escape(folded)}\b", exclusion):
                return True
        return False

    genres: list[str] = []
    for phrase, value in _GENRE_KEYWORDS:
        if (
            _contains_whole_phrase(normalized, phrase)
            and value not in genres
            and not _conflicts(value)
        ):
            genres.append(value)
    themes: list[str] = []
    for phrase, value in _THEME_PHRASES:
        if (
            _contains_whole_phrase(normalized, phrase)
            and value not in themes
            and not _conflicts(value)
        ):
            themes.append(value)
    reading_preferences: dict = {}
    if themes:
        reading_preferences["preferred_themes"] = themes
    return {"preferred_genres": genres, "reading_preferences": reading_preferences}
