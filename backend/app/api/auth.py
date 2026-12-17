from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_google_verifier
from app.core.security import create_access_token
from app.db import get_db
from app.models.resume import Resume
from app.models.roadmap import Roadmap, RoadmapStep
from app.models.role import JobDescription, MatchResult
from app.models.skill import ProfileSkill
from app.models.verification import VerificationAttempt
from app.models.user import User
from app.services import storage
from app.core.config import get_settings
from app.schemas.auth import DevLoginRequest, GoogleLoginRequest, ProfileUpdate, TokenResponse, UserOut
from app.services.google_verifier import GoogleTokenError

router = APIRouter()


@router.post("/auth/google", response_model=TokenResponse)
def google_login(body: GoogleLoginRequest, db: Session = Depends(get_db),
                 verify=Depends(get_google_verifier)):
    try:
        identity = verify(body.id_token)
    except GoogleTokenError:
        # Do not reveal why verification failed.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid Google token")
    user = db.scalar(select(User).where(User.google_sub == identity.sub))
    if user is None:
        user = User(google_sub=identity.sub, email=identity.email, name=identity.name)
        db.add(user)
    else:
        user.email, user.name = identity.email, identity.name
    db.commit()
    return TokenResponse(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.post("/auth/dev-login", response_model=TokenResponse)
def dev_login(body: DevLoginRequest, db: Session = Depends(get_db)):
    """Test login for local development only. Answers 404 unless DEV_LOGIN_ENABLED=true in development."""
    s = get_settings()
    if not (s.dev_login_enabled and s.environment == "development"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")
    sub = f"dev:{body.email.lower()}"   # cannot collide with real Google ids, which are numeric
    user = db.scalar(select(User).where(User.google_sub == sub))
    if user is None:
        user = User(google_sub=sub, email=body.email.lower(), name=body.name)
        db.add(user)
        db.commit()
    return TokenResponse(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch("/auth/me", response_model=UserOut)
def update_me(body: ProfileUpdate, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    data = body.model_dump(exclude_unset=True)
    if "target_role" in data:
        user.target_role = data["target_role"]
    if "college_year" in data:
        user.college_year = data["college_year"]
    if data.get("consent") is True and user.consent_at is None:
        user.consent_at = datetime.now(timezone.utc)
    db.commit()
    return user


@router.delete("/account", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Deletes the user and everything they own: resume rows and stored files."""
    for resume in db.scalars(select(Resume).where(Resume.user_id == user.id)).all():
        db.delete(resume)  # explicit, because SQLite does not enforce ON DELETE CASCADE by default
    for va in db.scalars(select(VerificationAttempt).where(VerificationAttempt.user_id == user.id)).all():
        db.delete(va)
    for rm in db.scalars(select(Roadmap).where(Roadmap.user_id == user.id)).all():
        for st in db.scalars(select(RoadmapStep).where(RoadmapStep.roadmap_id == rm.id)).all():
            db.delete(st)
        db.delete(rm)
    db.flush()
    for m in db.scalars(select(MatchResult).where(MatchResult.user_id == user.id)).all():
        db.delete(m)
    db.flush()
    for jd in db.scalars(select(JobDescription).where(JobDescription.user_id == user.id)).all():
        db.delete(jd)
    for ps in db.scalars(select(ProfileSkill).where(ProfileSkill.user_id == user.id)).all():
        db.delete(ps)
    storage.delete_user_dir(user.id)
    db.delete(user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
