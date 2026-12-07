from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_consent
from app.api.resumes import _get_owned
from app.db import get_db
from app.models.skill import ProfileSkill, Skill
from app.models.user import User
from app.schemas.skill import (AnalyzeResult, ManualSkillIn, ProfileSkillOut, SkillSearchItem,
                               SkillStatusUpdate)
from app.services.extraction_config import EXTRACTOR_VERSION
from app.services.skill_extractor import EVIDENCE_RANK, extract_skills
from app.services.skill_seed import seed_skills
from app.services.taxonomy import get_taxonomy

router = APIRouter(tags=["skills"])


def _out(ps: ProfileSkill, skill: Skill) -> ProfileSkillOut:
    return ProfileSkillOut(id=ps.id, skill=skill.name, category=skill.category, status=ps.status,
                           source=ps.source, evidence_level=ps.evidence_level,
                           confidence=ps.confidence, match_type=ps.match_type)


@router.post("/resumes/{resume_id}/analyze", response_model=AnalyzeResult)
def analyze_resume(resume_id: int, user: User = Depends(require_consent), db: Session = Depends(get_db)):
    """Extract skills with classical NLP and merge them into the profile as suggestions.

    The user's own choices are never overwritten: confirmed stays confirmed, rejected stays rejected.
    """
    resume = _get_owned(db, user, resume_id)
    skills_by_name = seed_skills(db)
    rows = {r.skill_id: r for r in db.scalars(select(ProfileSkill).where(ProfileSkill.user_id == user.id))}
    new = updated = kept = 0
    touched: list[tuple[ProfileSkill, Skill]] = []
    extracted = extract_skills(resume.text)
    for e in extracted:
        skill = skills_by_name[e.name]
        row = rows.get(skill.id)
        if row is None:
            row = ProfileSkill(user_id=user.id, skill_id=skill.id, status="suggested", source="resume",
                               evidence_level=e.evidence_level, confidence=e.confidence,
                               match_type=e.match_type)
            db.add(row)
            new += 1
        elif row.status == "suggested":
            row.evidence_level, row.confidence, row.match_type = e.evidence_level, e.confidence, e.match_type
            updated += 1
        else:
            # confirmed/rejected: status is the user's choice. Evidence is derived, so it may only go up.
            kept += 1
            if EVIDENCE_RANK[e.evidence_level] > EVIDENCE_RANK[row.evidence_level]:
                row.evidence_level = e.evidence_level
        touched.append((row, skill))
    db.commit()
    return AnalyzeResult(extractor_version=EXTRACTOR_VERSION, found=len(extracted), new=new,
                         updated=updated, kept_user_choice=kept,
                         skills=[_out(r, s) for r, s in touched])


@router.get("/profile/skills", response_model=list[ProfileSkillOut])
def list_profile_skills(status_filter: str | None = Query(default=None, alias="status",
                                                           pattern="^(suggested|confirmed|rejected)$"),
                        user: User = Depends(require_consent), db: Session = Depends(get_db)):
    q = (select(ProfileSkill, Skill).join(Skill, Skill.id == ProfileSkill.skill_id)
         .where(ProfileSkill.user_id == user.id).order_by(Skill.name))
    if status_filter:
        q = q.where(ProfileSkill.status == status_filter)
    return [_out(ps, s) for ps, s in db.execute(q).all()]


def _get_owned_profile_skill(db: Session, user: User, ps_id: int) -> tuple[ProfileSkill, Skill]:
    ps = db.get(ProfileSkill, ps_id)
    if ps is None or ps.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Skill not found")
    return ps, db.get(Skill, ps.skill_id)


@router.patch("/profile/skills/{ps_id}", response_model=ProfileSkillOut)
def set_skill_status(ps_id: int, body: SkillStatusUpdate, user: User = Depends(require_consent),
                     db: Session = Depends(get_db)):
    ps, skill = _get_owned_profile_skill(db, user, ps_id)
    ps.status = body.status
    db.commit()
    return _out(ps, skill)


@router.post("/profile/skills", response_model=ProfileSkillOut, status_code=status.HTTP_201_CREATED)
def add_manual_skill(body: ManualSkillIn, user: User = Depends(require_consent),
                     db: Session = Depends(get_db)):
    sd = get_taxonomy().resolve(body.skill)
    if sd is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "Unknown skill. Use the skill search to find the exact name")
    skill = seed_skills(db)[sd.name]
    ps = db.scalar(select(ProfileSkill).where(ProfileSkill.user_id == user.id,
                                              ProfileSkill.skill_id == skill.id))
    if ps is None:
        ps = ProfileSkill(user_id=user.id, skill_id=skill.id, status="confirmed", source="manual",
                          evidence_level="listed", confidence=1.0, match_type="manual")
        db.add(ps)
    else:
        ps.status = "confirmed"  # the user explicitly added it
    db.commit()
    return _out(ps, skill)


@router.get("/skills/search", response_model=list[SkillSearchItem])
def search_skills(q: str = Query(min_length=1, max_length=50), limit: int = Query(default=10, ge=1, le=25),
                  user: User = Depends(get_current_user)):
    return [SkillSearchItem(name=s.name, category=s.category) for s in get_taxonomy().search(q, limit)]
