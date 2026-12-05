
import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from database.models.library import ReadingStatus


MetadataName = Annotated[str, Field(min_length=1, max_length=80)]
PacingValue = Literal["Slow", "Moderate", "Fast"]
LengthValue = Literal["Short", "Medium", "Long", "Epic"]


def _normalize_names(values: list[str]) -> list[str]:
    normalized = []
    seen = set()
    for value in values:
        name = value.strip()
        slug = re.sub(r"[^\w-]+", "-", name.casefold(), flags=re.UNICODE)
        slug = re.sub(r"-+", "-", slug).strip("-")
        if not slug:
            raise ValueError("Metadata names must contain letters or numbers")
        if slug not in seen:
            normalized.append(name)
            seen.add(slug)
    return normalized


class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    author: str | None = Field(default=None, max_length=255)
    description: str | None = None
    source: str = Field(default="manual", max_length=100)
    external_id: str | None = Field(default=None, max_length=255)
    cover_url: str | None = Field(default=None, max_length=500)
    genres: list[MetadataName] = Field(default_factory=list, max_length=30)
    themes: list[MetadataName] = Field(default_factory=list, max_length=30)
    tags: list[MetadataName] = Field(default_factory=list, max_length=40)
    tone: str | None = Field(default=None, max_length=60)
    pacing: PacingValue | None = None
    length_category: LengthValue | None = None
    # Compatibility field: the route stores this in the caller's library.
    status: ReadingStatus | None = None

    @field_validator("status", mode="before")
    @classmethod
    def map_legacy_reading_status(cls, value):
        if value == "Currently Reading":
            return ReadingStatus.READING.value
        return value

    @field_validator("genres", "themes", "tags")
    @classmethod
    def normalize_metadata_lists(cls, values):
        return _normalize_names(values)

    @field_validator("tone")
    @classmethod
    def normalize_tone(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        if not any(character.isalnum() for character in value):
            raise ValueError("Tone must contain letters or numbers")
        return value


class BookUpdate(BaseModel):
    """Partial metadata update; omitted fields remain unchanged."""

    genres: list[MetadataName] | None = Field(default=None, max_length=30)
    themes: list[MetadataName] | None = Field(default=None, max_length=30)
    tags: list[MetadataName] | None = Field(default=None, max_length=40)
    tone: str | None = Field(default=None, max_length=60)
    pacing: PacingValue | None = None
    length_category: LengthValue | None = None

    @field_validator("genres", "themes", "tags")
    @classmethod
    def normalize_metadata_lists(cls, values):
        return None if values is None else _normalize_names(values)

    @field_validator("tone")
    @classmethod
    def normalize_tone(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        if not any(character.isalnum() for character in value):
            raise ValueError("Tone must contain letters or numbers")
        return value


class BookResponse(BaseModel):
    id: int
    title: str
    author: str | None
    description: str | None
    source: str
    external_id: str | None
    cover_url: str | None
    genres: list[str] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    tone: str | None = None
    pacing: PacingValue | None = None
    length_category: LengthValue | None = None
    # This is always the authenticated caller's status, never book-level data.
    status: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_validator("genres", "themes", "tags", mode="before")
    @classmethod
    def serialize_metadata_names(cls, values):
        if values is None:
            return []
        return [getattr(value, "name", value) for value in values]



class RoyalRoadImport(BaseModel):
    url: str = Field(min_length=10, max_length=500)


class LibraryEntryCreate(BaseModel):
    status: ReadingStatus = ReadingStatus.WANT_TO_READ
    rating: int | None = Field(default=None, ge=1, le=5)
    chapters_read: int | None = Field(default=None, ge=0)
    personal_notes: str | None = None


class LibraryEntryUpdate(BaseModel):
    status: ReadingStatus | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    chapters_read: int | None = Field(default=None, ge=0)
    personal_notes: str | None = None

    @field_validator("status", mode="before")
    @classmethod
    def reject_null_status(cls, value):
        if value is None:
            raise ValueError("Reading status cannot be null")
        return value


class LibraryEntryResponse(BaseModel):
    book_id: int
    status: ReadingStatus
    rating: int | None
    chapters_read: int | None
    date_added: datetime
    updated_at: datetime
    personal_notes: str | None
    book: BookResponse

    model_config = ConfigDict(from_attributes=True)
