"""Build validated, source-grounded suitability reports without DB storage."""

from __future__ import annotations

from backend.schemas.evaluation import (
    CandidateEvaluationEvidence,
    CandidateEvaluationInput,
    CandidateEvaluationOutput,
    RatingEvidenceResponse,
    ReviewFindingResponse,
    SourceReviewEvidence,
    SuitabilityEvaluation,
)


def source_reference_url(source: str, external_id: str | None) -> str | None:
    """Return only URLs supported by a known, currently implemented source."""
    if source.casefold() == "royalroad" and external_id and external_id.isdigit():
        return f"https://www.royalroad.com/fiction/{external_id}"
    if source.casefold() == "openlibrary" and external_id:
        return f"https://openlibrary.org/works/{external_id}"
    return None


def build_evaluation_input(book, evidence: CandidateEvaluationEvidence | None = None):
    """Combine catalog facts with optional source evidence supplied by an adapter."""
    return CandidateEvaluationInput(
        book_id=book.id,
        title=book.title,
        author=book.author,
        description=book.description,
        genres=[item.name for item in book.genres],
        themes=[item.name for item in book.themes],
        tags=[item.name for item in book.tags],
        tone=book.tone,
        pacing=book.pacing,
        length_category=book.length_category,
        source=book.source,
        external_id=book.external_id,
        source_reference_url=source_reference_url(book.source, book.external_id),
        source_evidence=evidence or CandidateEvaluationEvidence(),
    )


def _external_review_evidence(candidate) -> CandidateEvaluationEvidence:
    """Build transient review evidence from permitted candidate snippets.

    Only well-formed snippets are used; missing fields are skipped rather than
    fabricated. The content is untrusted scraped text and is never persisted.
    """
    reviews: list[SourceReviewEvidence] = []
    for snippet in getattr(candidate, "review_snippets", []) or []:
        if not isinstance(snippet, dict):
            continue
        review_id = snippet.get("review_id")
        source = snippet.get("source")
        text = snippet.get("text")
        if not (isinstance(review_id, str) and review_id.strip()):
            continue
        if not (isinstance(source, str) and source.strip()):
            continue
        if not (isinstance(text, str) and text.strip()):
            continue
        reference_url = snippet.get("reference_url")
        registrable_domain = snippet.get("registrable_domain") or source
        reviews.append(
            SourceReviewEvidence(
                review_id=review_id.strip()[:200],
                source=source.strip()[:100],
                text=text.strip()[:10000],
                reference_url=reference_url if isinstance(reference_url, str) else None,
                registrable_domain=registrable_domain.strip().lower()[:200] if isinstance(registrable_domain, str) else None,
            )
        )
    return CandidateEvaluationEvidence(reviews=reviews)


def build_external_evaluation_input(
    candidate, evidence: CandidateEvaluationEvidence | None = None
):
    """Build an evaluation input for an ephemeral external discovery."""
    return CandidateEvaluationInput(
        book_id=candidate.candidate_id,
        title=candidate.title,
        author=candidate.author,
        description=candidate.description,
        genres=list(candidate.genres),
        themes=[],
        tags=list(candidate.tags),
        tone=None,
        pacing=None,
        length_category=None,
        source=candidate.source,
        external_id=candidate.external_id,
        source_reference_url=candidate.source_url
        or source_reference_url(candidate.source, candidate.external_id),
        source_evidence=evidence or _external_review_evidence(candidate),
    )


def build_suitability_evaluation(
    candidate: CandidateEvaluationInput,
    output: CandidateEvaluationOutput,
) -> SuitabilityEvaluation:
    """Attach only evidence references that exist in the input record."""
    source_evidence = candidate.source_evidence
    valid_rating_indexes = set(range(len(source_evidence.ratings)))
    valid_review_ids = {review.review_id for review in source_evidence.reviews}
    rating_refs = {
        index for index in output.rating_evidence_ids if index in valid_rating_indexes
    }
    review_refs = {
        review_id
        for review_id in output.review_evidence_ids
        if review_id in valid_review_ids
    }

    # Map review_id -> registrable_domain for independence checking
    review_id_to_domain = {
        review.review_id: (review.registrable_domain or review.source).lower()
        for review in source_evidence.reviews
    }

    findings = []
    for finding in output.recurring_review_findings:
        referenced = list(
            dict.fromkeys(
                review_id
                for review_id in finding.review_ids
                if review_id in valid_review_ids
            )
        )
        # A "recurring" theme must cite at least two distinct registrable domains.
        referenced_domains = {
            review_id_to_domain.get(review_id, "unknown")
            for review_id in referenced
        }
        if len(referenced_domains) >= 2:
            findings.append(
                ReviewFindingResponse(
                    kind=finding.kind,
                    finding=finding.finding,
                    review_count=len(referenced),
                    source_references=referenced,
                )
            )

    has_description = bool(candidate.description and candidate.description.strip())
    has_metadata = bool(
        candidate.genres
        or candidate.themes
        or candidate.tags
        or candidate.tone
        or candidate.pacing
        or candidate.length_category
    )
    has_ratings = bool(source_evidence.ratings)
    has_reviews = bool(source_evidence.reviews)
    valid_review_analysis = bool(has_reviews and review_refs)
    missing_data = []
    if not has_description:
        missing_data.append("Book description unavailable")
    if not has_metadata:
        missing_data.append("Structured book metadata unavailable")
    if not has_ratings:
        missing_data.append("Source rating and rating count unavailable")
    elif not rating_refs:
        missing_data.append("No verifiable source-rating citation returned")
    if not has_reviews:
        missing_data.append("Reader review data unavailable")
    elif not valid_review_analysis:
        missing_data.append("No verifiable reader-review citations returned")

    return SuitabilityEvaluation(
        suitability=output.suitability,
        description_evidence_status="available" if has_description else "unavailable",
        description_assessment=(
            output.description_assessment if has_description else None
        ),
        metadata_evidence_status="available" if has_metadata else "unavailable",
        metadata_assessment=output.metadata_assessment if has_metadata else None,
        rating_evidence_status="available" if has_ratings else "unavailable",
        # Raw values are copied from source evidence, never model-generated.
        # Convert explicitly: pydantic v2 will not validate a different
        # BaseModel instance (SourceRatingEvidence) as RatingEvidenceResponse.
        ratings=[
            RatingEvidenceResponse.model_validate(rating.model_dump())
            for rating in source_evidence.ratings
        ],
        rating_interpretation=(
            output.rating_interpretation if has_ratings and rating_refs else None
        ),
        review_evidence_status="available" if has_reviews else "unavailable",
        review_sentiment=(
            output.review_sentiment if valid_review_analysis else None
        ),
        review_count_assessed=len(review_refs) if valid_review_analysis else 0,
        review_source_domains=sorted({
            review_id_to_domain.get(review_id, "unknown")
            for review_id in review_refs
        }) if has_reviews else [],
        recurring_review_findings=findings if has_reviews else [],
        missing_data=missing_data,
    )
