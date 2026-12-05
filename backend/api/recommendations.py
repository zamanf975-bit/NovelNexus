from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user
from backend.core.database import get_db
from backend.core.rate_limit import get_recommendations_search_rate_limit
from backend.schemas.recommendation import (
    RecommendationResponse,
    RecommendationSearchRequest,
    RecommendationSearchResponse,
)
from backend.services.recommendation_service import get_recommendations
from backend.services.semantic_recommendation_service import search_recommendations
from database.models.user import User


router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


@router.get("/", response_model=list[RecommendationResponse])
def list_recommendations(
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return personalized catalog matches for the authenticated user only."""
    return get_recommendations(db, current_user.id, limit)


@router.post("/search", response_model=RecommendationSearchResponse)
def search_catalog_recommendations(
    request: RecommendationSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _rate_limit: None = Depends(get_recommendations_search_rate_limit),
):
    """Find catalog books for the authenticated reader's one-shot query."""
    return search_recommendations(
        db,
        current_user.id,
        request.query,
        request.limit,
    )
