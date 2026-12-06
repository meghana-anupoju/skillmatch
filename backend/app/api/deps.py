from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db import get_db
from app.models.user import User
from app.services.google_verifier import GoogleIdentity, verify_google_id_token

bearer = HTTPBearer(auto_error=False)


def get_google_verifier():
    """Dependency so tests can swap in a fake verifier."""
    return verify_google_id_token


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    if creds is None:
        raise unauthorized
    user_id = decode_access_token(creds.credentials)
    if user_id is None:
        raise unauthorized
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized
    return user


def require_consent(user: User = Depends(get_current_user)) -> User:
    """Resume features need the user's consent first (brief Section 11)."""
    if user.consent_at is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Consent is required before using resumes")
    return user


__all__ = ["get_current_user", "require_consent", "get_google_verifier", "GoogleIdentity"]
