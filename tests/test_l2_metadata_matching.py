"""Phase L2.5 metadata-aware matching tests (fully offline).

Covers: protagonist gender/type, power-system, platform, and publication-status
matching against verified ``book_details`` fields and reserved-prefix tags;
unknown/NULL never matches; the same fact in tag + details counts once;
hard-avoid binds to verified metadata and wins over contradictory soft
preferences; no inference from genre/title; document-builder inclusion rules;
deterministic parser phrases.
"""

from types import SimpleNamespace

from backend.services.query_preferences import extract_query_positive_preferences
from backend.services.recommendation_scoring import score_book
from backend.services.semantic_recommendation_service import build_book_document


def _details(**kw):
    base = dict(
        protagonist_gender=None,
        protagonist_characteristics=None,
        power_system=None,
        platform=None,
        publication_status=None,
    )
    base.update(kw)
    return SimpleNamespace(**base)


def _book(title="Some Book", genres=(), themes=(), tags=(), description="", details=None):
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
        details=details,
    )


def _score(book, pref):
    return score_book(book, [], {"preferred_themes": [pref]})


# --- Protagonist gender/type -------------------------------------------------

def test_male_protagonist_matches_details_gender():
    book = _book(details=_details(protagonist_gender="male"))
    result = _score(book, "male protagonist")
    assert result.score == 100.0
    assert any("book_details" in e for e in result.matching_evidence)


def test_male_protagonist_matches_tag_when_no_details():
    book = _book(tags=["protagonist-male"])
    result = _score(book, "male protagonist")
    assert result.score == 100.0
    assert any("tag metadata" in e for e in result.matching_evidence)


def test_same_fact_in_tag_and_details_counts_once():
    only_details = _book(details=_details(protagonist_gender="male"))
    only_tag = _book(tags=["protagonist-male"])
    both = _book(tags=["protagonist-male"], details=_details(protagonist_gender="male"))
    assert _score(both, "male protagonist").score == _score(only_details, "male protagonist").score == 100.0
    assert _score(both, "male protagonist").score == _score(only_tag, "male protagonist").score
    assert len(_score(both, "male protagonist").matching_preferences) == 1


def test_female_and_ensemble_protagonist_match():
    assert _score(_book(details=_details(protagonist_gender="female")), "female protagonist").score == 100.0
    assert _score(_book(details=_details(protagonist_gender="ensemble")), "ensemble cast").score == 100.0
    assert _score(_book(tags=["protagonist-female"]), "female lead").score == 100.0


def test_opposite_gender_does_not_match():
    book = _book(details=_details(protagonist_gender="female"), tags=["protagonist-female"])
    assert _score(book, "male protagonist").score == 0.0


def test_unknown_gender_never_matches():
    unknown = _book(details=_details(protagonist_gender="unknown"))
    missing = _book(details=_details())
    no_details = _book()
    for book in (unknown, missing, no_details):
        assert _score(book, "male protagonist").score == 0.0
        assert _score(book, "ensemble").score == 0.0


def test_no_gender_inference_from_genre_or_title():
    book = _book(title="Male Protagonist Tales", genres=["Fantasy"])  # title alone is not metadata
    # Title/description fallback is the pre-existing text path; with an empty
    # description and no structured metadata there must be no metadata match.
    result = _score(book, "male protagonist")
    assert not any("metadata" in e for e in result.matching_evidence)


def test_protagonist_characteristics_phrase_matches():
    book = _book(details=_details(protagonist_characteristics="A villain protagonist who schemes"))
    result = _score(book, "villain protagonist")
    assert result.score == 100.0
    assert any("characteristics" in e for e in result.matching_evidence)


# --- Power system ------------------------------------------------------------

def test_time_loop_matches_details_power_system():
    book = _book(details=_details(power_system="Time save-point: redo life on death"))
    assert _score(book, "time loops").score == 0.0  # plural phrase not in text; tag path below
    book2 = _book(details=_details(power_system="A time loop resets the day"))
    result = _score(book2, "time loop")
    assert result.score == 100.0
    assert any("power-system" in e for e in result.matching_evidence)


def test_time_loop_matches_power_tag():
    book = _book(tags=["power-time-loop"])
    assert _score(book, "time loops").score == 100.0


def test_litrpg_and_system_preferences_match_power_tags():
    assert _score(_book(tags=["power-litrpg"]), "litrpg").score == 100.0
    assert _score(_book(tags=["power-system"]), "system").score == 100.0
    assert _score(_book(details=_details(power_system="System LitRPG merged world")), "litrpg").score == 100.0


def test_unknown_power_system_never_matches():
    book = _book(details=_details(power_system="unknown"))
    assert _score(book, "cultivation").score == 0.0
    assert _score(book, "system").score == 0.0


# --- Platform and publication status -----------------------------------------

def test_platform_preference_matches_details_and_tag():
    by_details = _book(details=_details(platform="Royal Road"))
    by_tag = _book(tags=["platform-royal-road"])
    assert _score(by_details, "royal road").score == 100.0
    assert _score(by_tag, "royal road").score == 100.0
    assert _score(_book(details=_details(platform="unknown")), "royal road").score == 0.0


def test_publication_status_preference():
    ongoing = _book(details=_details(publication_status="ongoing"))
    unknown = _book(details=_details(publication_status="unknown"))
    assert _score(ongoing, "ongoing").score == 100.0
    assert _score(unknown, "ongoing").score == 0.0
    assert _score(ongoing, "completed").score == 0.0  # no fabricated completion


# --- Hard constraints against verified metadata ------------------------------

def test_cultivation_exclusion_still_binds_theme_and_power_tag():
    by_theme = _book(themes=["Cultivation"], genres=["Fantasy"])
    by_tag = _book(tags=["power-cultivation"], genres=["Fantasy"])
    for book in (by_theme, by_tag):
        result = score_book(book, ["Fantasy"], {"content_to_avoid": ["cultivation"],
                                                 "preferred_themes": ["Cultivation"]})
        assert result.score == 0.0
        assert result.avoided_matches


def test_contradictory_preference_and_avoid_hard_avoid_wins():
    book = _book(details=_details(protagonist_gender="male"), tags=["protagonist-male"])
    result = score_book(book, [], {"preferred_themes": ["male protagonist"],
                                    "content_to_avoid": ["male protagonist"]})
    assert result.score == 0.0
    assert result.avoided_matches == ("male protagonist",)


def test_avoid_time_loop_binds_power_tag():
    book = _book(tags=["power-time-loop"], genres=["Fantasy"])
    result = score_book(book, ["Fantasy"], {"content_to_avoid": ["time loop"]})
    assert result.score == 0.0
    assert result.avoided_matches


def test_negated_metadata_text_does_not_trigger_avoid():
    book = _book(details=_details(power_system="A cultivation-free world with no cultivation"))
    result = score_book(book, ["Fantasy"], {"content_to_avoid": ["cultivation"]})
    assert not result.avoided_matches


# --- Document builder ----------------------------------------------------------

def test_document_includes_known_details_and_skips_unknown():
    book = _book(
        title="T", themes=["Time loops"], tags=["power-time-loop"],
        details=_details(protagonist_gender="male",
                         power_system="Time save-point: redo life on death",
                         platform="unknown",
                         publication_status="ongoing"),
    )
    document = build_book_document(book)
    assert "Protagonist: male" in document
    assert "Power system: Time save-point: redo life on death" in document
    assert "Publication status: ongoing" in document
    assert "Platform:" not in document  # unknown omitted, never indexed as content


def test_document_unchanged_without_details():
    book = _book(title="T", description="Desc")
    assert "Protagonist:" not in build_book_document(book)
    assert "Power system:" not in build_book_document(book)


# --- Deterministic parser ------------------------------------------------------

def test_parser_extracts_protagonist_platform_status_and_time_loop():
    prefs = extract_query_positive_preferences(
        "I want a male protagonist story with time loops, set on royal road, ongoing")
    themes = prefs["reading_preferences"].get("preferred_themes", [])
    assert "male protagonist" in themes
    assert "time loops" in themes
    assert "royal road" in themes
    assert "ongoing" in themes


def test_parser_extracts_female_and_ensemble():
    prefs = extract_query_positive_preferences("female lead with an ensemble cast")
    themes = prefs["reading_preferences"].get("preferred_themes", [])
    assert "female protagonist" in themes
    assert "ensemble" in themes
