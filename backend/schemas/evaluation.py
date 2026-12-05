"""Pydantic contracts for source evidence and suitability evaluations."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SourceRatingEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = Field(min_length=1, max_length=100)
    average_rating: float = Field(ge=0)
    rating_count: int = Field(ge=0)
    rating_scale: float = Field(gt=0)
    reference_url: str | None = None

    @model_validator(mode="after")
    def validate_scale(self):
        if self.average_rating > self.rating_scale:
            raise ValueError("average_rating cannot exceed rating_scale")
        return self


class SourceReviewEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_id: str = Field(min_length=1, max_length=200)
    source: str = Field(min_length=1, max_length=100)
    text: str = Field(min_length=1, max_length=10000)
    reference_url: str | None = None
    # Registrable domain (e.g., example.com) for independent source counting.
    # Multiple reviews from the same registrable domain count as one source.
    registrable_domain: str | None = None


class CandidateEvaluationEvidence(BaseModel):
    """Ephemeral source evidence; never persisted by NovelNexus."""

    ratings: list[SourceRatingEvidence] = Field(default_factory=list, max_length=10)
    reviews: list[SourceReviewEvidence] = Field(default_factory=list, max_length=100)


class CandidateEvaluationInput(BaseModel):
    book_id: int | str
    title: str
    author: str | None = None
    description: str | None = None
    genres: list[str] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    tone: str | None = None
    pacing: str | None = None
    length_category: str | None = None
    source: str
    external_id: str | None = None
    source_reference_url: str | None = None
    source_evidence: CandidateEvaluationEvidence = Field(
        default_factory=CandidateEvaluationEvidence
    )


class ReviewFindingOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["strength", "criticism"]
    finding: str = Field(min_length=1, max_length=300)
    review_ids: list[str] = Field(min_length=2, max_length=20)


class CandidateEvaluationOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    book_id: int | str
    suitability: Literal["strong", "moderate", "weak", "insufficient evidence"]
    description_assessment: str | None = Field(default=None, max_length=500)
    metadata_assessment: str | None = Field(default=None, max_length=500)
    rating_evidence_ids: list[int] = Field(default_factory=list)
    rating_interpretation: str | None = Field(default=None, max_length=300)
    review_evidence_ids: list[str] = Field(default_factory=list)
    review_sentiment: Literal["positive", "mixed", "neutral", "negative"] | None = None
    recurring_review_findings: list[ReviewFindingOutput] = Field(
        default_factory=list, max_length=20
    )


class CandidateEvaluationSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evaluations: list[CandidateEvaluationOutput] = Field(max_length=50)


class RankedCandidateOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    book_id: int | str
    rationale: str = Field(min_length=1, max_length=500)


class RecommendationAnalystOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ranked_candidates: list[RankedCandidateOutput] = Field(max_length=50)


class RatingEvidenceResponse(SourceRatingEvidence):
    pass


class BookSourceReference(BaseModel):
    source: str
    external_id: str | None = None
    url: str | None = None


class ReviewFindingResponse(BaseModel):
    kind: Literal["strength", "criticism"]
    finding: str
    review_count: int
    source_references: list[str]


class SuitabilityEvaluation(BaseModel):
    suitability: Literal["strong", "moderate", "weak", "insufficient evidence"]
    description_evidence_status: Literal["available", "unavailable"]
    description_assessment: str | None = None
    metadata_evidence_status: Literal["available", "unavailable"]
    metadata_assessment: str | None = None
    rating_evidence_status: Literal["available", "unavailable"]
    ratings: list[RatingEvidenceResponse] = Field(default_factory=list)
    rating_interpretation: str | None = None
    review_evidence_status: Literal["available", "unavailable"]
    review_sentiment: Literal["positive", "mixed", "neutral", "negative"] | None = None
    review_count_assessed: int = 0
    # Distinct registrable domains that provided review evidence
    review_source_domains: list[str] = Field(default_factory=list)
    recurring_review_findings: list[ReviewFindingResponse] = Field(default_factory=list)
    missing_data: list[str] = Field(default_factory=list)
