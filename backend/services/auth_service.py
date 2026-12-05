import logging
import re
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.models import User
from database.models.user_profile import UserProfile
from backend.core.security import hash_password
from backend.schemas.auth import UserRegister
from backend.core.security import hash_password, verify_password
from backend.core.logging_config import get_logger

logger = get_logger("novelnexus.backend.auth")


def register_user(db: Session, user_data: UserRegister) -> User:
    # Check whether the username already exists.
    existing_username = db.scalar(
        select(User).where(User.username == user_data.username)
    )

    if existing_username:
        raise ValueError("Username already exists")

    # Check whether the email already exists.
    existing_email = db.scalar(
        select(User).where(User.email == user_data.email)
    )

    if existing_email:
        raise ValueError("Email already registered")

    # Hash the password before storing it.
    hashed_password = hash_password(user_data.password)

    # Create a new user object.
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password,
        is_active=True,
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError as exc:
        db.rollback()
        logger.warning(
            "Database operation failed operation=user_registration error_type=%s",
            type(exc).__name__,
        )
        raise ValueError("Username or email already exists")

    return new_user

def authenticate_user(db: Session, email: str, password: str):
    # Find the user by email.
    user = db.scalar(
        select(User).where(User.email == email)
    )

    # Reject invalid email or password.
    if not user:
        return None

    if not verify_password(password, user.hashed_password):
        return None

    # Reject inactive accounts.
    if not user.is_active:
        return None

    return user


def _unique_username(db: Session, base: str) -> str:
    """Derive a unique username from an email local part or name."""
    cleaned = re.sub(r"[^\w.-]", "", base or "reader").strip(".-") or "reader"
    cleaned = cleaned[:40]
    candidate = cleaned
    suffix = 1
    while db.scalar(select(User).where(User.username == candidate)):
        suffix += 1
        candidate = f"{cleaned}{suffix}"
    return candidate


def authenticate_or_create_google_user(db: Session, claims: dict) -> User:
    """Return the user for a verified Google identity, creating one if needed.

    Account-linking policy (takeover-safe):
    - Existing Google account (matching ``google_sub``) -> sign in.
    - Email belongs to an existing password account -> refuse (no auto-link).
    - Otherwise -> create a new Google account + profile.

    Never trusts frontend-supplied identity; ``claims`` must come from
    ``verify_google_id_token``.
    """
    google_sub = claims["sub"]
    email = claims["email"]
    email_verified = claims.get("email_verified") is True
    if not email_verified:
        raise ValueError("Your Google email is not verified.")

    existing_google = db.scalar(
        select(User).where(User.google_sub == google_sub)
    )
    if existing_google:
        if not existing_google.is_active:
            raise ValueError("This account is inactive.")
        return existing_google

    email_owner = db.scalar(select(User).where(User.email == email))
    if email_owner is not None:
        # Never auto-link solely on email match; require the password flow.
        raise ValueError(
            "An account with this email already exists. "
            "Please sign in with your password."
        )

    name = claims.get("name") or claims.get("given_name") or email.split("@")[0]
    username = _unique_username(db, name)
    # Google accounts have no password; store an unusable random hash.
    new_user = User(
        username=username,
        email=email,
        hashed_password=hash_password(secrets.token_urlsafe(32)),
        google_sub=google_sub,
        auth_provider="google",
        is_active=True,
    )

    try:
        db.add(new_user)
        db.flush()
        db.add(UserProfile(user_id=new_user.id, display_name=name))
        db.commit()
        db.refresh(new_user)
    except IntegrityError as exc:
        db.rollback()
        logger.warning(
            "Database operation failed operation=google_user_create error_type=%s",
            type(exc).__name__,
        )
        raise ValueError("Could not create Google account. Please try again.")

    return new_user
