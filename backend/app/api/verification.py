import json
import random
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_consent
from app.core.config import get_settings
from app.db import get_db
from app.engine.verification import draw, grade, public_view
from app.models.skill import ProfileSkill, Skill
from app.models.user import User
from app.models.verification import VerificationAttempt
from app.schemas.verification import (BadgeOut, ResultOut, StartOut, StartRequest, SubmitRequest,
                                      VerifiableSkillOut)
from app.services.question_bank import VERIFIABLE_SKILLS, get_bank, pool_for
from app.services.skill_seed import seed_skills
from app.services.taxonomy import get_taxonomy

router = APIRouter(prefix="/verification", tags=["verification"])


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime | None) -> datetime | None:
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)  # SQLite drops the timezone
    return dt


def _retry_after(db: Session, user: User, skill: str) -> int | None:
    """Seconds until the user may try again after a failed or expired attempt, or None."""
    last = db.scalar(select(VerificationAttempt).where(
        VerificationAttempt.user_id == user.id, VerificationAttempt.skill == skill,
        VerificationAttempt.status.in_(("failed", "expired"))).order_by(VerificationAttempt.id.desc()))
    if last is None:
        return None
    ready = _aware(last.ended_at) + timedelta(hours=get_settings().verification_cooldown_hours)
    left = int((ready - _now()).total_seconds())
    return left if left > 0 else None


def _is_verified(db: Session, user: User, skill: str) -> bool:
    row = db.execute(select(ProfileSkill).join(Skill, Skill.id == ProfileSkill.skill_id)
                     .where(ProfileSkill.user_id == user.id, Skill.name == skill)).scalars().first()
    return bool(row and row.evidence_level == "verified" and row.status == "confirmed")


def _expire_if_late(db: Session, attempt: VerificationAttempt) -> None:
    if attempt.status == "open" and _now() > _aware(attempt.expires_at):
        attempt.status, attempt.ended_at = "expired", _aware(attempt.expires_at)
        db.commit()


@router.get("/skills", response_model=list[VerifiableSkillOut])
def verifiable_skills(user: User = Depends(require_consent), db: Session = Depends(get_db)):
    s, bank = get_settings(), get_bank()
    out = []
    for skill in VERIFIABLE_SKILLS:
        total = sum(q.skill == skill for q in bank)
        reviewed = sum(q.skill == skill and q.reviewed for q in bank)
        pool = total if s.verification_allow_unreviewed else reviewed
        for a in db.scalars(select(VerificationAttempt).where(
                VerificationAttempt.user_id == user.id, VerificationAttempt.skill == skill,
                VerificationAttempt.status == "open")):
            _expire_if_late(db, a)
        out.append(VerifiableSkillOut(skill=skill, total_questions=total, reviewed_questions=reviewed,
                                      available=pool >= s.verification_questions,
                                      verified=_is_verified(db, user, skill),
                                      retry_after_seconds=_retry_after(db, user, skill)))
    return out


def _start_out(a: VerificationAttempt) -> StartOut:
    s = get_settings()
    return StartOut(attempt_id=a.id, skill=a.skill, expires_at=_aware(a.expires_at),
                    time_limit_minutes=s.verification_minutes, pass_correct=s.verification_pass_correct,
                    questions=public_view(json.loads(a.questions_json)))


@router.post("/start", response_model=StartOut, status_code=status.HTTP_201_CREATED)
def start(body: StartRequest, user: User = Depends(require_consent), db: Session = Depends(get_db)):
    s = get_settings()
    sd = get_taxonomy().resolve(body.skill)
    if sd is None or sd.name not in VERIFIABLE_SKILLS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            f"Verification is only available for: {', '.join(VERIFIABLE_SKILLS)}")
    skill = sd.name
    pool = pool_for(skill, s.verification_allow_unreviewed)
    if len(pool) < s.verification_questions:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "This check is not available yet: its questions have not been reviewed")
    if _is_verified(db, user, skill):
        raise HTTPException(status.HTTP_409_CONFLICT, "You already hold this badge")
    # An attempt still in progress is returned as is, so nobody can re-roll questions to see more of them.
    open_attempt = db.scalar(select(VerificationAttempt).where(
        VerificationAttempt.user_id == user.id, VerificationAttempt.skill == skill,
        VerificationAttempt.status == "open").order_by(VerificationAttempt.id.desc()))
    if open_attempt is not None:
        _expire_if_late(db, open_attempt)
        if open_attempt.status == "open":
            return _start_out(open_attempt)
    wait = _retry_after(db, user, skill)
    if wait:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                            f"You can try {skill} again in about {max(1, wait // 60)} minutes",
                            headers={"Retry-After": str(wait)})
    entries = draw(pool, s.verification_questions, random.SystemRandom())
    now = _now()
    attempt = VerificationAttempt(user_id=user.id, skill=skill, started_at=now,
                                  expires_at=now + timedelta(minutes=s.verification_minutes),
                                  total=len(entries), questions_json=json.dumps(entries))
    db.add(attempt)
    db.commit()
    return _start_out(attempt)


def _award_badge(db: Session, user: User, skill: str) -> None:
    skill_row = seed_skills(db)[skill]
    ps = db.scalar(select(ProfileSkill).where(ProfileSkill.user_id == user.id,
                                              ProfileSkill.skill_id == skill_row.id))
    if ps is None:
        db.add(ProfileSkill(user_id=user.id, skill_id=skill_row.id, status="confirmed", source="verify",
                            evidence_level="verified", confidence=1.0, match_type="verified"))
    else:
        ps.status, ps.evidence_level, ps.confidence = "confirmed", "verified", 1.0


@router.post("/{attempt_id}/submit", response_model=ResultOut)
def submit(attempt_id: int, body: SubmitRequest, user: User = Depends(require_consent),
           db: Session = Depends(get_db)):
    s = get_settings()
    attempt = db.get(VerificationAttempt, attempt_id)
    if attempt is None or attempt.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attempt not found")
    if attempt.status != "open":
        raise HTTPException(status.HTTP_409_CONFLICT, "This attempt has already ended")
    if _now() > _aware(attempt.expires_at) + timedelta(seconds=s.verification_grace_seconds):
        attempt.status, attempt.ended_at = "expired", _now()
        db.commit()
        raise HTTPException(status.HTTP_410_GONE, "Time is up. This attempt has expired")
    entries = json.loads(attempt.questions_json)
    numbers = [a.number for a in body.answers]
    if len(set(numbers)) != len(numbers) or any(n > len(entries) for n in numbers):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid question numbers")
    result = grade(entries, {a.number: a.choice for a in body.answers}, s.verification_pass_correct)
    attempt.status = "passed" if result["passed"] else "failed"
    attempt.ended_at, attempt.correct_count = _now(), result["correct"]
    attempt.answers_json = json.dumps([a.model_dump() for a in body.answers])
    if result["passed"]:
        _award_badge(db, user, attempt.skill)
    db.commit()
    return ResultOut(attempt_id=attempt.id, skill=attempt.skill, correct=result["correct"],
                     total=result["total"], passed=result["passed"], pass_correct=s.verification_pass_correct,
                     review=result["review"], badge_earned=result["passed"],
                     retry_after_seconds=None if result["passed"] else _retry_after(db, user, attempt.skill))


@router.get("/badges", response_model=list[BadgeOut])
def badges(user: User = Depends(require_consent), db: Session = Depends(get_db)):
    rows = db.execute(select(ProfileSkill, Skill).join(Skill, Skill.id == ProfileSkill.skill_id).where(
        ProfileSkill.user_id == user.id, ProfileSkill.status == "confirmed",
        ProfileSkill.evidence_level == "verified")).all()
    out = []
    for _ps, skill in sorted(rows, key=lambda r: r[1].name):
        when = db.scalar(select(VerificationAttempt.ended_at).where(
            VerificationAttempt.user_id == user.id, VerificationAttempt.skill == skill.name,
            VerificationAttempt.status == "passed").order_by(VerificationAttempt.id.desc()))
        out.append(BadgeOut(skill=skill.name, verified_at=_aware(when)))
    return out
