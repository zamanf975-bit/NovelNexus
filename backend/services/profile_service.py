
import re

from sqlalchemy.orm import Session

from database.models.library import Genre, UserPreferredGenre
from database.models.user_profile import UserProfile
from backend.schemas.profile import ProfileUpdate


def get_user_profile(db: Session, user_id: int):
    return (
        db.query(UserProfile)
        .filter(UserProfile.user_id == user_id)
        .first()
    )


def update_user_profile(
    db: Session,
    user_id: int,
    profile_data: ProfileUpdate,
):
    profile = get_user_profile(db, user_id)

    if profile is None:
        profile = UserProfile(user_id=user_id)
        db.add(profile)

    update_data = profile_data.model_dump(exclude_unset=True, mode="json")
    preferred_genres = update_data.pop("preferred_genres", ...)

    for field, value in update_data.items():
        setattr(profile, field, value)

    if preferred_genres is not ...:
        profile.genre_preferences = []
        db.flush()

        seen_slugs = set()
        for raw_name in preferred_genres or []:
            name = raw_name.strip()
            slug = re.sub(r"[^\w-]+", "-", name.casefold(), flags=re.UNICODE)
            slug = re.sub(r"-+", "-", slug).strip("-")
            if not slug:
                raise ValueError("Genre names must contain letters or numbers")
            if slug in seen_slugs:
                continue
            seen_slugs.add(slug)

            genre = db.query(Genre).filter(Genre.slug == slug).first()
            if genre is None:
                genre = Genre(name=name, slug=slug)
                db.add(genre)
                db.flush()

            profile.genre_preferences.append(
                UserPreferredGenre(genre=genre)
            )

    db.commit()
    db.refresh(profile)

    return profile
