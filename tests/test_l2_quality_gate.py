"""Phase L2.1 pre-import quality gate regression tests (fully offline).

Covers: theme alias normalization in the production scorer (confirmed
equivalents match; unrelated concepts never merge), the genres/themes
weight rebalance (perfect theme-only match outranks generic genre-only
match), the evidence-breadth ranking tie-break, and the seed mapping
conventions (tag encoding, theme canonicalization, explicit-only genre
overrides, provenance sidecar).
"""

from types import SimpleNamespace

import pytest

from backend.services.recommendation_service import rank_sort_key
from backend.services.recommendation_scoring import CATEGORY_WEIGHTS, score_book
from backend.services.seed_catalog_mapping import (
    PROPOSED_GENRE_OVERRIDES,
    canonicalize_themes,
    encode_tags,
    map_seed_record,
    validate_tag_encoding,
)
from backend.services.theme_aliases import themes_match


def _book(title="Some Book", genres=(), themes=(), tags=(), description=""):
    return SimpleNamespace(
        title=title,
        author="An Author",
        description=description,
        genres=list(genres),
        themes=list(themes),
        tags=list(tags),
        tone=None,
        pacing=None,
        length_category=None,
    )


def _theme_score(book_themes, preference):
    book = _book(themes=book_themes)
    return score_book(book, [], {"preferred_themes": [preference]})


# ---------------------------------------------------------------------------
# Theme alias normalization in the production scorer
# ---------------------------------------------------------------------------


def test_magic_school_matches_magic_academy_preference():
    result = _theme_score(["Magic school"], "Magic academy")
    assert result.score == 100.0
    assert any("Magic academy" in label for label in result.matching_preferences)


def test_magic_academy_matches_magic_school_preference():
    result = _theme_score(["Magic academy"], "Magic school")
    assert result.score == 100.0


def test_quest_quets_alias_both_directions():
    assert _theme_score(["Quests"], "Quest").score == 100.0
    assert _theme_score(["Quest"], "Quests").score == 100.0


def test_unrelated_themes_are_never_merged():
    # "Dark magic" is not "Magic academy"; "Rescue quest" is not "Quest";
    # bare "Magic" does not match the narrower "Magic academy".
    assert _theme_score(["Dark magic"], "Magic academy").score == 0.0
    assert _theme_score(["Rescue quest"], "Quest").score == 0.0
    assert _theme_score(["Magic academy"], "Magic").score == 0.0
    assert _theme_score(["Magic"], "Magic academy").score == 0.0


def test_theme_singular_plural_variants():
    assert themes_match("time loop", ["Time loops"]) is True
    assert themes_match("Time Loops", ["time loop"]) is True
    assert themes_match("dragon", ["Dragons"]) is True


# ---------------------------------------------------------------------------
# Category weighting: theme-only perfect match outranks genre-only match
# ---------------------------------------------------------------------------


def test_category_weights_sum_to_one_and_theme_dominates_genre():
    assert sum(CATEGORY_WEIGHTS.values()) == pytest.approx(1.0)
    assert CATEGORY_WEIGHTS["preferred_themes"] > CATEGORY_WEIGHTS["genres"]


def test_perfect_theme_match_outranks_generic_genre_match():
    prefs = {"preferred_themes": ["Time loops"]}
    genre_only = _book(genres=["Fantasy"])
    theme_only = _book(themes=["Time loops"])
    genre_score = score_book(genre_only, ["Fantasy"], prefs)
    theme_score = score_book(theme_only, ["Fantasy"], prefs)
    assert theme_score.score > genre_score.score
    assert theme_score.score == pytest.approx(57.14, abs=0.01)
    assert genre_score.score == pytest.approx(42.86, abs=0.01)


# ---------------------------------------------------------------------------
# Ranking tie-break: evidence breadth before id
# ---------------------------------------------------------------------------


def _item(book_id, score, prefs, genres):
    return {
        "book": SimpleNamespace(id=book_id),
        "score": score,
        "matching_preferences": prefs,
        "matching_genres": genres,
    }


def test_rank_sort_key_prefers_evidence_breadth_over_id():
    thin_high_id = _item(99, 50.0, ["a"], ["Fantasy"])
    rich_low_id = _item(1, 50.0, ["a", "b"], ["Fantasy"])
    ordered = sorted([thin_high_id, rich_low_id], key=rank_sort_key, reverse=True)
    assert ordered[0] is rich_low_id


def test_rank_sort_key_genre_breadth_then_id():
    fewer_genres = _item(50, 50.0, ["a", "b"], ["Fantasy"])
    more_genres = _item(2, 50.0, ["a", "b"], ["Fantasy", "Epic"])
    ordered = sorted([fewer_genres, more_genres], key=rank_sort_key, reverse=True)
    assert ordered[0] is more_genres

    low_id = _item(3, 50.0, ["a"], [])
    high_id = _item(9, 50.0, ["a"], [])
    ordered = sorted([low_id, high_id], key=rank_sort_key, reverse=True)
    assert ordered[0] is high_id  # final deterministic tie-break unchanged


# ---------------------------------------------------------------------------
# Tag encoding convention (collision-safe reserved prefixes)
# ---------------------------------------------------------------------------


def _rec(**overrides):
    base = {
        "work_id": "some-book",
        "canonical_title": "Some Book",
        "author": "An Author",
        "synopsis": "A synopsis.",
        "genres": ["Fantasy"],
        "themes": ["Magic"],
        "protagonist_gender": "unknown",
        "platform": "unknown",
        "power_system": "unknown",
        "source_id": "/works/OL123W",
        "source_name": "Open Library",
        "canonical_url": "https://openlibrary.org/works/OL123W",
        "metadata_url": "https://openlibrary.org/works/OL123W",
        "alternative_titles": [],
        "original_language": "unknown",
        "publication_status": "unknown",
        "protagonist_characteristics": "unknown",
        "verification_status": "verified",
        "confidence": "high",
        "verified_at": "2026-12-10",
        "notes": "",
        "cover_url": None,
    }
    base.update(overrides)
    return base


def test_encode_tags_from_verified_fields_only():
    rec = _rec(
        protagonist_gender="female",
        platform="Royal Road",
        power_system="System LitRPG merged with eastern cultivation (class and skill systems)",
    )
    assert encode_tags(rec) == [
        "protagonist-female",
        "platform-royal-road",
        "power-cultivation",
        "power-litrpg",
        "power-system",
    ]


def test_encode_tags_unknowns_emit_nothing_never_invented():
    assert encode_tags(_rec()) == []
    assert encode_tags(_rec(power_system="Dragon bonding: dragons bond riders")) == []
    assert encode_tags(_rec(protagonist_gender="ensemble")) == ["protagonist-ensemble"]
    assert encode_tags(_rec(power_system="Time save-point: redo life on death")) == [
        "power-time-loop"
    ]


def test_tag_encoding_rejects_non_reserved_names():
    with pytest.raises(ValueError):
        validate_tag_encoding(["female protagonist"])
    with pytest.raises(ValueError):
        validate_tag_encoding(["cultivation"])


# ---------------------------------------------------------------------------
# Theme canonicalization at mapping time
# ---------------------------------------------------------------------------


def test_canonicalize_themes_aliases_and_dedupes():
    assert canonicalize_themes(["Magic school", "Quests", "Quest", "Magic"]) == [
        "Magic academy",
        "Quest",
        "Magic",
    ]
    assert canonicalize_themes(["Rescue quest"]) == ["Rescue quest"]


# ---------------------------------------------------------------------------
# Seed mapping: source/external_id, explicit genre overrides, provenance
# ---------------------------------------------------------------------------


def test_map_seed_record_core_mapping():
    mapped = map_seed_record(_rec(themes=["Magic school", "Quests"]))
    book = mapped["book"]
    assert book["source"] == "open_library"
    assert book["external_id"] == "OL123W"
    assert book["title"] == "Some Book"
    assert book["themes"] == ["Magic academy", "Quest"]
    assert book["tags"] == []
    assert mapped["provenance"]["work_id"] == "some-book"
    assert mapped["provenance"]["canonical_url"] == "https://openlibrary.org/works/OL123W"


def test_genre_overrides_applied_only_when_explicitly_passed():
    rec = _rec(work_id="iron-prince", genres=[])
    assert map_seed_record(rec)["book"]["genres"] == []
    overridden = map_seed_record(rec, genre_overrides=PROPOSED_GENRE_OVERRIDES)
    assert overridden["book"]["genres"] == ["Science Fiction"]


def test_proposed_genre_overrides_stay_inside_seed_vocabulary():
    seed_vocabulary = {
        "Action & Adventure",
        "Adventure",
        "Epic",
        "Epic Fantasy",
        "Fantasy",
        "Hard Science Fiction",
        "High Fantasy",
        "Historical",
        "LitRPG",
        "Mystery",
        "Romance",
        "Science Fantasy",
        "Science Fiction",
        "Urban Fantasy",
    }
    assert set(PROPOSED_GENRE_OVERRIDES) == {"iron-prince", "the-perfect-run"}
    for genres in PROPOSED_GENRE_OVERRIDES.values():
        assert genres and set(genres) <= seed_vocabulary
