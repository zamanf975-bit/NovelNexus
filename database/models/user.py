
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.core.database import Base


class User(Base):
    __tablename__ = "users"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True)

    # Account information
    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    # Store password hashes, never plain-text passwords
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # Google Sign-In identity. Stable Google "sub" claim; never a password.
    google_sub: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=True,
    )

    # Which authentication method created/owns this account.
    auth_provider: Mapped[str] = mapped_column(
        String(20),
        default="password",
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    # One-to-one relationship with UserProfile
    profile: Mapped["UserProfile | None"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    library_entries: Mapped[list["UserLibraryEntry"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
