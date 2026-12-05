
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.core.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    # Primary key and foreign key
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )

    display_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    bio: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    preferred_language: Mapped[str] = mapped_column(
        String(10),
        default="en",
        nullable=False
    )

    reading_preferences: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Relationship with User
    user: Mapped["User"] = relationship(
        back_populates="profile"
    )

    genre_preferences: Mapped[list["UserPreferredGenre"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="UserPreferredGenre.genre_id",
    )

    @property
    def preferred_genres(self) -> list[str]:
        return [preference.genre.name for preference in self.genre_preferences]
