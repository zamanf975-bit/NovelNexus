from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    Request,
    Cookie,
)
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import create_access_token
from fastapi import Depends
from backend.api.deps import get_current_user
from database.models.user import User
from backend.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse,
    GoogleLogin,
)
from backend.services.auth_service import (
    register_user,
    authenticate_user,
    authenticate_or_create_google_user,
)
from backend.services.google_auth_service import verify_google_id_token
from backend.services import google_oauth_service as google_oauth
from backend.core.config import settings
from backend.core.rate_limit import get_register_rate_limit, get_login_rate_limit

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    data: UserRegister,
    db: Session = Depends(get_db),
    _rate_limit: None = Depends(get_register_rate_limit()),
):
    try:
        user = register_user(db, data)
        return user

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )


@router.post("/login", response_model=TokenResponse)
def login(
    data: UserLogin,
    db: Session = Depends(get_db),
    _rate_limit: None = Depends(get_login_rate_limit()),
):
    user = authenticate_user(db, data.email, data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    access_token = create_access_token(str(user.id))

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.post("/google", response_model=TokenResponse)
def google_login(
    data: GoogleLogin,
    db: Session = Depends(get_db),
    _rate_limit: None = Depends(get_login_rate_limit()),
):
    """Exchange a Google ID token for a NovelNexus JWT.

    The ID token is verified on the backend (signature, issuer, audience,
    expiry, email-verified). Identity is taken from the Google ``sub`` claim.
    """
    try:
        claims = verify_google_id_token(data.id_token, settings.google_client_id)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
        )

    try:
        user = authenticate_or_create_google_user(db, claims)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )

    access_token = create_access_token(str(user.id))

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }
@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return current_user


# =========================================================
# GOOGLE OAUTH 2.0 AUTHORIZATION CODE FLOW
# =========================================================

_STATE_COOKIE = "g_oauth_state"


def _frontend_redirect(suffix: str) -> RedirectResponse:
    base = settings.google_frontend_redirect_uri.rstrip("/")
    return RedirectResponse(url=f"{base}{suffix}", status_code=302)


@router.get("/google/authorize")
def google_authorize(g_oauth_state: str | None = Cookie(default=None)):
    """Start the flow: create CSRF state and redirect to Google's consent page."""
    if not settings.google_client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Sign-In is not configured on the server.",
        )

    state = google_oauth.create_state()
    url = google_oauth.build_authorization_url(
        settings.google_client_id, settings.google_redirect_uri, state
    )
    response = RedirectResponse(url=url, status_code=302)
    secure = settings.google_redirect_uri.lower().startswith("https://")
    response.set_cookie(
        _STATE_COOKIE,
        state,
        httponly=True,
        samesite="lax",
        secure=secure,
        max_age=600,
        path="/",
    )
    return response


@router.get("/google/callback")
def google_callback(
    code: str | None = None,
    state: str | None = None,
    g_oauth_state: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
):
    """Handle Google's redirect: validate state, exchange code, issue JWT."""
    # CSRF: state must match the cookie and be a valid single-use state.
    if not code or not state or not g_oauth_state or state != g_oauth_state:
        return _frontend_redirect("?gauth_error=state")
    if not google_oauth.validate_state(state):
        return _frontend_redirect("?gauth_error=state")

    try:
        tokens = google_oauth.exchange_authorization_code(
            code,
            settings.google_client_id,
            settings.google_client_secret,
            settings.google_redirect_uri,
        )
        claims = verify_google_id_token(
            tokens["id_token"], settings.google_client_id
        )
        user = authenticate_or_create_google_user(db, claims)
    except ValueError:
        return _frontend_redirect("?gauth_error=invalid")

    access_token = create_access_token(str(user.id))
    session_code = google_oauth.store_session(access_token)

    response = _frontend_redirect(f"?sess={session_code}")
    response.delete_cookie(_STATE_COOKIE, path="/")
    return response


class GoogleSessionExchange(BaseModel):
    code: str = Field(min_length=10, max_length=200)


@router.post("/google/session", response_model=TokenResponse)
def google_session(data: GoogleSessionExchange):
    """Exchange the one-time session code for the NovelNexus JWT."""
    access_token = google_oauth.consume_session(data.code)
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired sign-in session.",
        )
    return {"access_token": access_token, "token_type": "bearer"}