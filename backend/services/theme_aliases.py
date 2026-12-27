"""Explicit theme-name alias normalization (Phase L2.1).

Single source of truth for confirmed-equivalent theme names. The map is
deliberately tiny and explicit: only pairs confirmed during the L2 catalog
preparation are listed. Unrelated concepts are never merged (e.g. "magic"
does not alias to "magic academy", "dark magic" stays distinct, and
"rescue quest" is not folded into "quest").

Matching semantics:
- Names are compared after normalization (casefolded, non-word runs collapsed
  to single spaces), the same normalization the scorer uses elsewhere.
- Aliases canonicalize to one key (e.g. both "magic school" and
  "magic academy" -> "magic academy"; "quests" -> "quest").
- As a narrow morphological tolerance mirroring the avoided-content matcher,
  singular/plural variants of the final token are also compared
  ("quest" ~ "quests", "time loop" ~ "time loops"). This is exact
  trailing-"s" toggling only — no stemming.
"""

from __future__ import annotations

import re

# normalized alias -> normalized canonical key
THEME_ALIASES: dict[str, str] = {
    "magic school": "magic academy",
    "quests": "quest",
}

# normalized canonical key -> display name preserved in stored metadata
THEME_CANONICAL_DISPLAY: dict[str, str] = {
    "magic academy": "Magic academy",
    "quest": "Quest",
}


def normalize_theme_name(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(re.findall(r"[\w]+", value.casefold(), flags=re.UNICODE))


def canonical_theme_key(value: object) -> str:
    """Normalized canonical key for a theme name (alias-resolved)."""
    key = normalize_theme_name(value)
    return THEME_ALIASES.get(key, key)


def canonical_theme_display(value: object) -> str:
    """Display name to store for a theme (canonical when aliased)."""
    key = canonical_theme_key(value)
    if key in THEME_CANONICAL_DISPLAY:
        return THEME_CANONICAL_DISPLAY[key]
    if isinstance(value, str):
        return value.strip()
    return key


def theme_variants(normalized_key: str) -> set[str]:
    """Canonical key plus trailing-s singular/plural variants."""
    variants = {normalized_key}
    if normalized_key.endswith("s") and len(normalized_key) > 3:
        variants.add(normalized_key[:-1])
    elif normalized_key:
        variants.add(normalized_key + "s")
    return variants


def themes_match(preference: object, book_theme_names) -> bool:
    """True when a theme preference matches any book theme, alias-aware."""
    pref_key = canonical_theme_key(preference)
    if not pref_key:
        return False
    pref_variants = theme_variants(pref_key)
    for name in book_theme_names or []:
        book_key = canonical_theme_key(name)
        if book_key and (book_key in pref_variants or pref_key in theme_variants(book_key)):
            return True
    return False
