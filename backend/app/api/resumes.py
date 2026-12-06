import os
import re

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_consent
from app.core.config import get_settings
from app.db import get_db
from app.models.resume import Resume
from app.models.user import User
from app.schemas.resume import ResumeDetail, ResumeSummary, ResumeTextIn
from app.services import storage
from app.services.resume_parser import (ALLOWED_EXTENSIONS, ParseError, extract_text,
                                        normalize_text, validate_resume_text)

router = APIRouter(prefix="/resumes", tags=["resumes"])


def _safe_name(name: str | None) -> str:
    base = os.path.basename((name or "resume").replace("\\", "/"))
    base = re.sub(r"[\x00-\x1f\x7f]", "", base).strip()
    return (base or "resume")[:200]


def _check_quota(db: Session, user: User) -> None:
    count = db.scalar(select(func.count()).select_from(Resume).where(Resume.user_id == user.id))
    if count >= get_settings().max_resumes_per_user:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "Resume limit reached. Delete an old resume first")


def _get_owned(db: Session, user: User, resume_id: int) -> Resume:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found")  # 404, never 403
    return resume


@router.post("", response_model=ResumeDetail, status_code=status.HTTP_201_CREATED)
async def upload_resume(file: UploadFile, user: User = Depends(require_consent),
                        db: Session = Depends(get_db)):
    s = get_settings()
    _check_quota(db, user)
    name = _safe_name(file.filename)
    ext = os.path.splitext(name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only PDF, DOCX and TXT files are allowed")
    data = await file.read(s.max_upload_bytes + 1)
    if len(data) > s.max_upload_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File is too large")
    try:
        text = extract_text(ext, data)
    except ParseError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    path = storage.save_file(user.id, data, ext)
    try:
        resume = Resume(user_id=user.id, filename=name, source="upload", storage_path=path,
                        size_bytes=len(data), text=text)
        db.add(resume)
        db.commit()
    except Exception:
        storage.delete_file(path)
        raise
    return resume


@router.post("/text", response_model=ResumeDetail, status_code=status.HTTP_201_CREATED)
def paste_resume(body: ResumeTextIn, user: User = Depends(require_consent),
                 db: Session = Depends(get_db)):
    _check_quota(db, user)
    text = normalize_text(body.text)
    try:
        validate_resume_text(text)
    except ParseError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    resume = Resume(user_id=user.id, filename=_safe_name(body.title), source="paste",
                    storage_path=None, size_bytes=len(text.encode("utf-8")), text=text)
    db.add(resume)
    db.commit()
    return resume


@router.get("", response_model=list[ResumeSummary])
def list_resumes(user: User = Depends(require_consent), db: Session = Depends(get_db)):
    return db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.id.desc())).all()


@router.get("/{resume_id}", response_model=ResumeDetail)
def get_resume(resume_id: int, user: User = Depends(require_consent), db: Session = Depends(get_db)):
    return _get_owned(db, user, resume_id)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(resume_id: int, user: User = Depends(require_consent), db: Session = Depends(get_db)):
    resume = _get_owned(db, user, resume_id)
    storage.delete_file(resume.storage_path)
    db.delete(resume)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
