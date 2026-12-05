
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ReadingPreferences(BaseModel):
    preferred_themes: list[str] = Field(default_factory=list, max_length=30)
    preferred_tones: list[str] = Field(default_factory=list, max_length=20)
    pacing: str | None = Field(default=None, max_length=80)
    desired_length: str | None = Field(default=None, max_length=80)
    content_to_avoid: list[str] = Field(default_factory=list, max_length=30)


class ProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=100)
    bio: str | None = None
    preferred_language: str = Field(default="en", max_length=10)
    preferred_genres: list[Annotated[str, Field(min_length=1, max_length=80)]] | None = Field(
        default=None,
        max_length=30,
    )
    reading_preferences: ReadingPreferences | None = None

    @field_validator("preferred_genres")
    @classmethod
    def normalize_genres(cls, genres):
        if genres is None:
            return None

        normalized = []
        seen = set()
        for genre in genres:
            name = genre.strip()
            slug = "-".join(name.casefold().split())
            if not name or not any(character.isalnum() for character in name):
                raise ValueError("Genre names must contain letters or numbers")
            if slug not in seen:
                normalized.append(name)
                seen.add(slug)
        return normalized


class ProfileResponse(BaseModel):
    user_id: int
    display_name: str | None
    bio: str | None
    preferred_language: str
    preferred_genres: list[str] = Field(default_factory=list)
    reading_preferences: ReadingPreferences | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
