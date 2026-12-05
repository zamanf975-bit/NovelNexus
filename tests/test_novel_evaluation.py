import pytest
from pydantic import ValidationError

from backend.schemas.evaluation import (
    CandidateEvaluationEvidence,
    CandidateEvaluationOutput,
    RatingEvidenceResponse,
    SourceRatingEvidence,
)
from backend.services.novel_evaluation import (
    build_evaluation_input,
    build_suitability_evaluation,
)


def _book():
    from types import SimpleNamespace

    return SimpleNamespace(
        id=7,
        title="Sky Pride",
        author="A. Author",
        description="A progression fantasy.",
        source="royalroad",
        external_id="123",
        genres=[],
        themes=[],
        tags=[],
        tone=None,
        pacing=None,
        length_category=None,
    )


def _evaluate(ratings):
    candidate = build_evaluation_input(
        _book(), CandidateEvaluationEvidence(ratings=ratings)
    )
    output = CandidateEvaluationOutput(
        book_id=7,
        suitability="strong",
        rating_evidence_ids=list(range(len(ratings))),
        rating_interpretation="Strong average.",
    )
    return build_suitability_evaluation(candidate, output)


def test_single_valid_rating_evidence_is_converted_without_error():
    evaluation = _evaluate(
        [
            SourceRatingEvidence(
                source="royalroad",
                average_rating=4.2,
                rating_count=120,
                rating_scale=5,
                reference_url="https://www.royalroad.com/fiction/123",
            )
        ]
    )

    assert evaluation.rating_evidence_status == "available"
    assert len(evaluation.ratings) == 1
    rating = evaluation.ratings[0]
    assert isinstance(rating, RatingEvidenceResponse)
    assert rating.source == "royalroad"
    assert rating.average_rating == 4.2
    assert rating.rating_count == 120
    assert rating.rating_scale == 5
    assert rating.reference_url == "https://www.royalroad.com/fiction/123"
    assert evaluation.rating_interpretation == "Strong average."


def test_multiple_rating_evidence_objects_preserve_order_and_fields():
    evaluation = _evaluate(
        [
            SourceRatingEvidence(
                source="royalroad",
                average_rating=4.0,
                rating_count=50,
                rating_scale=5,
            ),
            SourceRatingEvidence(
                source="goodreads",
                average_rating=3.5,
                rating_count=999,
                rating_scale=5,
                reference_url="https://example.test/book",
            ),
        ]
    )

    assert evaluation.rating_evidence_status == "available"
    assert [rating.source for rating in evaluation.ratings] == [
        "royalroad",
        "goodreads",
    ]
    assert [rating.average_rating for rating in evaluation.ratings] == [4.0, 3.5]
    assert evaluation.ratings[0].reference_url is None
    assert evaluation.ratings[1].reference_url == "https://example.test/book"


def test_optional_reference_url_absent_or_null_is_preserved():
    default_null = _evaluate(
        [
            SourceRatingEvidence(
                source="royalroad",
                average_rating=1.0,
                rating_count=1,
                rating_scale=5,
            )
        ]
    )
    explicit_null = _evaluate(
        [
            SourceRatingEvidence(
                source="royalroad",
                average_rating=1.0,
                rating_count=1,
                rating_scale=5,
                reference_url=None,
            )
        ]
    )

    assert default_null.ratings[0].reference_url is None
    assert explicit_null.ratings[0].reference_url is None


def test_invalid_rating_data_is_rejected():
    with pytest.raises(ValidationError):
        SourceRatingEvidence(
            source="royalroad",
            average_rating=6.0,
            rating_count=10,
            rating_scale=5,
        )

    with pytest.raises(ValidationError):
        SourceRatingEvidence(
            source="royalroad",
            average_rating=-1.0,
            rating_count=10,
            rating_scale=5,
        )

    with pytest.raises(ValidationError):
        SourceRatingEvidence(
            source="royalroad",
            average_rating=4.0,
            rating_count=-5,
            rating_scale=5,
        )

    with pytest.raises(ValidationError):
        SourceRatingEvidence(
            source="royalroad",
            average_rating=4.0,
            rating_count=10,
            rating_scale=0,
        )