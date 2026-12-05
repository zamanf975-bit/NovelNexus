"""Google OpenID Connect ID-token verification.

Verifies Google ID tokens using Google's public JWKS (the official signature
source) with PyJWT, which is already a project dependency. No new dependency
is introduced and no Google client secret is required to verify an ID token.

Only the token's signature, issuer, audience, expiry and email-verified status
are trusted. Identity is taken from the stable ``sub`` claim, never from
frontend-supplied profile fields.
"""

from __future__ import annotations

import jwt

from backend.core.logging_config import get_logger

logger = get_logger("novelnexus.backend.google_auth")

_GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
_GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")


def verify_google_id_token(id_token: str, client_id: str) -> dict:
    """Verify a Google ID token and return its claims.

    Raises ``ValueError`` with a user-safe message on any failure. Never logs
    the token or any secret.
    """
    if not id_token or not id_token.strip():
        raise ValueError("Missing Google ID token.")
    if not client_id:
        raise ValueError("Google Sign-In is not configured on the server.")

    try:
        jwks_client = jwt.PyJWKClient(_GOOGLE_JWKS_URL)
        signing_key = jwks_client.get_signing_key_from_jwt(id_token).key
    except Exception:
        logger.warning("Google JWKS/signing key retrieval failed error_type=%s",
                       "jwks_unavailable")
        raise ValueError("Could not verify Google sign-in. Please try again.")

    try:
        claims = jwt.decode(
            id_token,
            signing_key,
            algorithms=["RS256"],
            audience=client_id,
            options={"verify_exp": True, "require": ["exp", "sub", "email"]},
        )
    except jwt.ExpiredSignatureError:
        raise ValueError("Your Google sign-in expired. Please try again.")
    except jwt.InvalidAudienceError:
        raise ValueError("Google sign-in was not issued for this application.")
    except jwt.InvalidIssuerError:
        raise ValueError("Invalid Google sign-in issuer.")
    except jwt.InvalidSignatureError:
        raise ValueError("Invalid Google sign-in signature.")
    except jwt.InvalidTokenError:
        raise ValueError("Invalid Google ID token.")

    if claims.get("iss") not in _GOOGLE_ISSUERS:
        raise ValueError("Invalid Google sign-in issuer.")
    if claims.get("email_verified") is not True:
        raise ValueError("Your Google email is not verified.")
    if not claims.get("sub") or not claims.get("email"):
        raise ValueError("Incomplete Google account information.")

    return claims