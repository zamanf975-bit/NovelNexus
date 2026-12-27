"""Offline seed-record mapping for the L2 catalog import (Phase L2.1).

Pure functions: seed record dict -> BookCreate-shaped dict + provenance
sidecar. Nothing here touches the database, the network, or settings; the
actual import (separately approved later) will feed these dicts into the
existing ``book_service.create_book`` path.

Approved conventions (L2.1):
- ``source = "open_library"`` for every seed record.
- ``external_id`` = final path segment of the seed ``source_id``
  (the Open Library work key, e.g. ``OL17352669W``).
- Themes are alias-canonicalized via ``theme_aliases`` (confirmed
  equivalents only; unrelated concepts untouched).
- Tags are encoded from seed-verified fields only, under a collision-safe
  reserved-prefix convention (tag name == its slug):

  - ``protagonist-female`` / ``protagonist-male`` / ``protagonist-ensemble``
    from ``protagonist_gender`` (``unknown`` -> no tag; never inferred)
  - ``platform-<slug>`` from ``platform`` when known (e.g.
    ``platform-royal-road``); ``unknown`` -> no tag
  - ``power-<keyword>`` for curated keywords demonstrably present in the
    seed ``power_system`` text: cultivation, litrpg, system, time-loop
    (triggered by "time save-point" or "time loop"). ``unknown`` or
    unlisted mechanics -> no tag. Power *descriptions* are never copied
    into tags.

  Reserved prefixes (``protagonist-``, ``platform-``, ``power-``) keep
  encoded tags namespaced away from free-form tags and from genre/theme
  vocabularies, so slug collisions with curated terms cannot occur by
  construction; ``validate_tag_encoding`` asserts prefix membership and
  uniqueness for defense in depth.

Genre proposals (evidence-backed, NOT silently applied — callers must pass
``genre_overrides`` explicitly; see L2.1 report §3 for full evidence):

- ``iron-prince`` -> ``["Science Fiction"]``. Evidence: synopsis places the
  story with "the most powerful artificial intelligence in human history",
  a "CAD—a Combat Assistance Device", "one of the top military academies
  in the Collective", and combat-tournament circuits; seed themes are
  Military academy + Artificial intelligence. A humanity-scale
  technological setting, not a secondary-world fantasy frame.
- ``the-perfect-run`` -> ``["Urban Fantasy"]``. Evidence: synopsis places
  Ryan Romano in "New Rome, the glitzy capital of sin of a rebuilding
  Europe" among "mega-corporations, sponsored heroes, superpowered
  criminals, and true monsters", where "potions can grant the power to
  rule the world"; seed themes are Time loops + Superpowers. A
  city-centric contemporary frame with magic/supernatural elements —
  the seed vocabulary's Urban Fantasy (cf. Storm Front) fits; plain
  Fantasy was considered and rejected as less precise for the setting.
"""

from __future__ import annotations

import re

from backend.services.theme_aliases import canonical_theme_display

PROPOSED_SOURCE = "open_library"

# Explicit, reviewable genre proposals keyed by seed work_id. Applied only
# when a caller passes them as genre_overrides to map_seed_record.
PROPOSED_GENRE_OVERRIDES: dict[str, list[str]] = {
    "iron-prince": ["Science Fiction"],
    "the-perfect-run": ["Urban Fantasy"],
}

RESERVED_TAG_PREFIXES = ("protagonist-", "platform-", "power-")

# (trigger substrings in casefolded power_system text, tag) — first matching
# trigger per tag wins; each tag emitted at most once.
_POWER_TAG_TRIGGERS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("cultivation",), "power-cultivation"),
    (("litrpg",), "power-litrpg"),
    (("system",), "power-system"),
    (("time save-point", "time loop"), "power-time-loop"),
)


def _slug(name: str) -> str:
    value = re.sub(r"[^\w-]+", "-", name.casefold(), flags=re.UNICODE)
    return re.sub(r"-+", "-", value).strip("-")


def external_id_of(rec: dict) -> str | None:
    """Final path segment of the seed source_id (OL work key), or None."""
    sid = rec.get("source_id")
    if not isinstance(sid, str) or not sid.strip():
        return None
    return sid.strip().rstrip("/").split("/")[-1] or None


def encode_tags(rec: dict) -> list[str]:
    """Collision-safe encoded tags from seed-verified fields only."""
    tags: list[str] = []

    gender = rec.get("protagonist_gender")
    if gender == "female":
        tags.append("protagonist-female")
    elif gender == "male":
        tags.append("protagonist-male")
    elif gender == "ensemble":
        tags.append("protagonist-ensemble")

    platform = rec.get("platform")
    if isinstance(platform, str) and platform.strip() and platform.strip().casefold() != "unknown":
        tags.append(f"platform-{_slug(platform)}")

    power = rec.get("power_system")
    if isinstance(power, str) and power.strip() and power.strip().casefold() != "unknown":
        lowered = power.casefold()
        for triggers, tag in _POWER_TAG_TRIGGERS:
            if any(trigger in lowered for trigger in triggers):
                tags.append(tag)

    return validate_tag_encoding(tags)


def validate_tag_encoding(tags: list[str]) -> list[str]:
    """Assert reserved-prefix membership and slug uniqueness; dedupe in order."""
    seen: set[str] = set()
    result: list[str] = []
    for tag in tags:
        slug = _slug(tag)
        if not slug.startswith(RESERVED_TAG_PREFIXES):
            raise ValueError(f"encoded tag lacks reserved prefix: {tag!r}")
        if slug in seen:
            continue
        seen.add(slug)
        result.append(slug)
    return result


def canonicalize_themes(names) -> list[str]:
    """Alias-canonicalize theme display names; dedupe by slug, keep order."""
    seen: set[str] = set()
    result: list[str] = []
    for name in names or []:
        if not isinstance(name, str) or not name.strip():
            continue
        display = canonical_theme_display(name)
        slug = _slug(display)
        if not slug or slug in seen:
            continue
        seen.add(slug)
        result.append(display)
    return result


def _with_free_form_tags(rec: dict) -> list[str]:
    """Encoded reserved tags plus any free-form tags the seed provides.

    Free-form tags are preserved when present (e.g. Open Library subject
    tags) but never invented, never override encoded tags, and never collide
    with the reserved ``protagonist-``/``platform-``/``power-`` namespaces
    (those are reserved for encoded, evidence-backed values).
    """
    encoded = encode_tags(rec)
    seen = {_slug(tag) for tag in encoded}
    result = list(encoded)
    for raw in rec.get("tags") or []:
        if not isinstance(raw, str) or not raw.strip():
            continue
        slug = _slug(raw)
        if not slug or slug in seen or slug.startswith(RESERVED_TAG_PREFIXES):
            continue
        seen.add(slug)
        result.append(raw.strip())
    return result


def map_seed_record(rec: dict, *, genre_overrides: dict[str, list[str]] | None = None) -> dict:
    """Map one seed record to {"book": BookCreate-shaped dict, "provenance": {...}}.

    ``genre_overrides`` (keyed by seed work_id) is applied only when the
    caller passes them explicitly — proposals are never applied silently.
    Optional ``tone``/``pacing``/``length_category``/free-form ``tags`` are
    passed through when present and default to the prior behavior (None /
    encoded-only tags) when absent.
    """
    work_id = rec.get("work_id")
    genres = list(rec.get("genres") or [])
    if genre_overrides and work_id in genre_overrides:
        genres = list(genre_overrides[work_id])

    book = {
        "title": (rec.get("canonical_title") or "").strip(),
        "author": (rec.get("author") or "").strip() or None,
        "description": rec.get("synopsis"),
        "source": PROPOSED_SOURCE,
        "external_id": external_id_of(rec),
        "cover_url": rec.get("cover_url"),
        "genres": genres,
        "themes": canonicalize_themes(rec.get("themes")),
        "tags": _with_free_form_tags(rec),
        "tone": rec.get("tone"),
        "pacing": rec.get("pacing"),
        "length_category": rec.get("length_category"),
    }
    provenance = {
        "work_id": work_id,
        "source_name": rec.get("source_name"),
        "source_id": rec.get("source_id"),
        "canonical_url": rec.get("canonical_url"),
        "metadata_url": rec.get("metadata_url"),
        "alternative_titles": list(rec.get("alternative_titles") or []),
        "original_language": rec.get("original_language"),
        "publication_status": rec.get("publication_status"),
        "protagonist_gender": rec.get("protagonist_gender"),
        "protagonist_characteristics": rec.get("protagonist_characteristics"),
        "power_system": rec.get("power_system"),
        "platform": rec.get("platform"),
        "verification_status": rec.get("verification_status"),
        "confidence": rec.get("confidence"),
        "verified_at": rec.get("verified_at"),
        "notes": rec.get("notes"),
    }
    return {"book": book, "provenance": provenance}
