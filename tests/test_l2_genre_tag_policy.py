"""Phase L2.6 genre/tag policy tests (fully offline).

Policy under test: Progression Fantasy is a first-class genre; at match time
its preference resolves through exact genre, the legacy Progression genre, or
the verified conjunction (Cultivation theme AND power-cultivation tag) —
never from a single signal, a vague genre, or the Iron Prince mapping.
Genre and tag dimensions stay distinct; cultivation exclusion unaffected;
theme-alias boundaries preserved.
"""

from types import SimpleNamespace

from backend.services.recommendation_scoring import score_book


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
        details=None,
    )


def _genre_score(book, genre):
    return score_book(book, [genre], {})


# --- Progression Fantasy policy ------------------------------------------------

def test_pf_preference_matches_exact_genre():
    book = _book(genres=["Progression Fantasy"])
    result = _genre_score(book, "Progression Fantasy")
    assert result.score == 100.0
    assert any("book genre metadata" in e for e in result.matching_evidence)


def test_pf_preference_matches_legacy_progression_genre():
    book = _book(genres=["Progression"])
    result = _genre_score(book, "Progression Fantasy")
    assert result.score == 100.0
    assert any("genre-equivalence" in e for e in result.matching_evidence)


def test_pf_preference_matches_verified_cultivation_evidence():
    # Defiance-of-the-Fall-shaped record: both verified signals present.
    book = _book(
        genres=["Fantasy", "LitRPG"],
        themes=["Cultivation", "System apocalypse"],
        tags=["power-cultivation", "power-litrpg", "power-system"],
    )
    result = _genre_score(book, "Progression Fantasy")
    assert result.score == 100.0
    assert any("genre-equivalence" in e for e in result.matching_evidence)


def test_pf_requires_both_verified_signals():
    theme_only = _book(themes=["Cultivation"])
    tag_only = _book(tags=["power-cultivation"])
    assert _genre_score(theme_only, "Progression Fantasy").score == 0.0
    assert _genre_score(tag_only, "Progression Fantasy").score == 0.0


def test_pf_never_inferred_for_iron_prince_mapping():
    # Approved mapping: Science Fiction only, military-academy theme, CAD
    # power text (details) but no cultivation theme/tag.
    book = SimpleNamespace(
        title="Iron Prince", author="B. O'Connor", description="",
        genres=["Science Fiction"], themes=["Military academy"],
        tags=["protagonist-male"], tone=None, pacing=None, length_category=None,
        details=SimpleNamespace(power_system="CAD with infinite growth potential"),
    )
    assert _genre_score(book, "Progression Fantasy").score == 0.0
    assert _genre_score(book, "Science Fiction").score == 100.0


def test_pf_equivalence_does_not_weaken_cultivation_exclusion():
    book = _book(genres=["Fantasy"], themes=["Cultivation"], tags=["power-cultivation"])
    result = score_book(book, ["Progression Fantasy"], {"content_to_avoid": ["cultivation"]})
    assert result.score == 0.0
    assert result.avoided_matches


# --- Genre/tag dimension distinction -------------------------------------------

def test_power_tag_does_not_satisfy_genre_preference():
    book = _book(tags=["power-litrpg"])  # tag only, no LitRPG genre
    assert _genre_score(book, "LitRPG").score == 0.0
    # ...while the theme-dimension preference resolves through the tag (L2.5).
    themed = score_book(book, [], {"preferred_themes": ["litrpg"]})
    assert themed.score == 100.0


def test_genre_preference_does_not_create_tag_evidence():
    book = _book(genres=["LitRPG"])
    themed = score_book(book, [], {"preferred_themes": ["litrpg"]})
    # Genre membership alone is not a power-system claim.
    assert themed.score == 0.0


# --- Alias boundaries preserved --------------------------------------------------

def test_dark_magic_never_matches_magic_academy():
    book = _book(themes=["Magic academy"])
    assert score_book(book, [], {"preferred_themes": ["Dark magic"]}).score == 0.0


def test_rescue_quest_never_matches_quest():
    book = _book(themes=["Rescue quest"])
    assert score_book(book, [], {"preferred_themes": ["Quest"]}).score == 0.0


def test_bare_magic_never_matches_magic_academy():
    book = _book(themes=["Magic academy"])
    assert score_book(book, [], {"preferred_themes": ["Magic"]}).score == 0.0


def test_confirmed_alias_still_matches():
    book = _book(themes=["Magic school"])
    assert score_book(book, [], {"preferred_themes": ["Magic academy"]}).score == 100.0


def test_approved_genre_mappings_unchanged_at_match_time():
    iron_prince = _book(genres=["Science Fiction"], themes=["Military academy"])
    perfect_run = _book(genres=["Urban Fantasy"], themes=["Time loops"])
    assert _genre_score(iron_prince, "Science Fiction").score == 100.0
    assert _genre_score(iron_prince, "Progression Fantasy").score == 0.0
    assert _genre_score(perfect_run, "Urban Fantasy").score == 100.0
    assert _genre_score(perfect_run, "Fantasy").score == 0.0
