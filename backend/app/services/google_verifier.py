"""Verify a Google ID token on the server. Tests replace this with a fake."""
from dataclasses import dataclass

from app.core.config import get_settings


class GoogleTokenError(Exception):
    pass


@dataclass
class GoogleIdentity:
    sub: str
    email: str
    name: str


def verify_google_id_token(token: str) -> GoogleIdentity:
    """Live verification against Google. UNVERIFIED until a real client id is configured."""
    from google.auth.transport import requests as g_requests
    from google.oauth2 import id_token

    client_id = get_settings().google_client_id
    if not client_id:
        raise GoogleTokenError("GOOGLE_CLIENT_ID is not configured")
    try:
        claims = id_token.verify_oauth2_token(token, g_requests.Request(), client_id)
    except ValueError as exc:
        raise GoogleTokenError("Invalid Google token") from exc
    if not claims.get("email_verified"):
        raise GoogleTokenError("Google email is not verified")
    return GoogleIdentity(sub=claims["sub"], email=claims["email"], name=claims.get("name", ""))
