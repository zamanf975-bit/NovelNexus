
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user
from backend.core.database import get_db
from backend.core.logging_config import get_logger
from backend.schemas.profile import ProfileUpdate, ProfileResponse
from backend.services.profile_service import (
    get_user_profile,
    update_user_profile,
)
from sqlalchemy.exc import IntegrityError
from database.models.user import User


router = APIRouter(prefix="/profile", tags=["Profile"])
logger = get_logger("novelnexus.backend.profile")


@router.get("/", response_model=ProfileResponse)
def read_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = get_user_profile(db, current_user.id)

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found. Please create your profile first.",
        )

    return profile


@router.put("/", response_model=ProfileResponse)
def save_profile(
    profile_data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return update_user_profile(
            db=db,
            user_id=current_user.id,
            profile_data=profile_data,
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
    except IntegrityError as exc:
        db.rollback()
        logger.warning(
            "Database operation failed operation=profile_update error_type=%s",
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not save profile preferences.",
        )
