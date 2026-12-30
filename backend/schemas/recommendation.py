from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.schemas.book import BookResponse
from backend.schemas.evaluation import BookSourceReference, SuitabilityEvaluation


class ExternalBookResponse(BaseModel):
    """A newly discovered book that is not (yet) a local MySQL catalog record."""

    candidate_id: str
    title: str
    author: str | None = None
    description: str | None = None
    cover_url: str | None = None
    source: str
    external_id: str
    source_url: str
    genres: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    metadata_available: bool = False
    # Optional provenance for hybrid web discovery (local/Open Library leave
    # these unset, so existing responses are unchanged).
    source_domain: str | None = None
    discovery_provider: str | None = None
    metadata_provenance: str | None = None
    # All source URLs discovered for this candidate (merged during dedup).
    source_urls: list[str] = Field(default_factory=list)
    # Review evidence metadata for transparency.
    review_source_domains: list[str] = Field(default_factory=list)
    review_count: int = 0


class RecommendationResponse(BaseModel):
    book: BookResponse | None = None
    external_book: ExternalBookResponse | None = None
    source_reference: BookSourceReference | None = None
    score: float = Field(
        ge=0,
        le=100,
        description="Relevance score from 0 to 100; it is not a probability.",
    )
    explanation: str
    matching_preferences: list[str] = Field(default_factory=list)
    matching_genres: list[str] = Field(default_factory=list)
    matching_evidence: list[str] = Field(default_factory=list)
    analyst_rank: int | None = Field(default=None, ge=1)
    evaluation: SuitabilityEvaluation | None = None
    # Additive Phase L1 live-research fields. Existing modes leave these
    # unset (None), so current clients and responses are unchanged.
    evidence_confidence: Literal["high", "medium", "low", "unknown"] | None = None
    relevance_score: float | None = Field(default=None, ge=0, le=100)

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def require_exactly_one_book(self):
        if (self.book is None) == (self.external_book is None):
            raise ValueError("Exactly one of book or external_book is required")
        return self


class RecommendationSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=10, ge=1, le=50)
    genre_filter: str | None = Field(default=None)
    theme_filter: str | None = Field(default=None)
    tone_filter: str | None = Field(default=None)
    pacing_filter: str | None = Field(default=None)
    length_filter: str | None = Field(default=None)

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Search query cannot be empty")
        return value


class RecommendationSearchResponse(BaseModel):
    recommendations: list[RecommendationResponse] = Field(default_factory=list)
    mode: Literal["agentic", "semantic", "deterministic_fallback", "live_research"]
    message: str | None = None
    # Additive Phase L1 live-research status: "complete" when all enabled
    # sources answered within budget, "partial" when the hard deadline cut
    # research short or a source was unavailable, "degraded" when only the
    # local catalog+Open Library legs ran (e.g. Tavily quota). None for
    # pre-existing modes.
    research_status: Literal["complete", "partial", "degraded"] | None = None
