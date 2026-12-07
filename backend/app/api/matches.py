import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_consent
from app.db import get_db
from app.engine.explain import build_explanation
from app.engine.scoring import TargetSkill, compute_match
from app.models.role import JobDescription, MatchResult, Role, RoleSkill
from app.models.skill import ProfileSkill, Skill
from app.models.user import User
from app.schemas.match import MatchOut, MatchRequest, MatchSummary, RoleOut
from app.services.jd_parser import parse_job_description
from app.services.role_seed import seed_roles

router = APIRouter(tags=["matches"])


def _role_out(db: Session, role: Role) -> RoleOut:
    rows = db.execute(select(RoleSkill, Skill).join(Skill, Skill.id == RoleSkill.skill_id)
                      .where(RoleSkill.role_id == role.id)).all()
    return RoleOut(id=role.id, name=role.name, description=role.description, is_template=role.is_template,
                   required=sorted(s.name for rs, s in rows if rs.importance == "required"),
                   preferred=sorted(s.name for rs, s in rows if rs.importance == "preferred"))


@router.get("/roles", response_model=list[RoleOut])
def list_roles(user: User = Depends(require_consent), db: Session = Depends(get_db)):
    return [_role_out(db, r) for r in seed_roles(db)]


@router.get("/roles/{role_id}", response_model=RoleOut)
def get_role(role_id: int, user: User = Depends(require_consent), db: Session = Depends(get_db)):
    seed_roles(db)
    role = db.get(Role, role_id)
    if role is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Role not found")
    return _role_out(db, role)


def _profile(db: Session, user: User) -> tuple[dict[str, str], set[str]]:
    """Confirmed skills (count towards the score) and suggested skills (do not count yet)."""
    rows = db.execute(select(ProfileSkill, Skill).join(Skill, Skill.id == ProfileSkill.skill_id)
                      .where(ProfileSkill.user_id == user.id)).all()
    confirmed = {s.name: ps.evidence_level for ps, s in rows if ps.status == "confirmed"}
    suggested = {s.name for ps, s in rows if ps.status == "suggested"}
    return confirmed, suggested


@router.post("/matches", response_model=MatchOut, status_code=status.HTTP_201_CREATED)
def create_match(body: MatchRequest, user: User = Depends(require_consent), db: Session = Depends(get_db)):
    jd_row = None
    if body.role_id is not None:
        seed_roles(db)
        role = db.get(Role, body.role_id)
        if role is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Role not found")
        rows = db.execute(select(RoleSkill, Skill).join(Skill, Skill.id == RoleSkill.skill_id)
                          .where(RoleSkill.role_id == role.id)).all()
        target = [TargetSkill(s.name, rs.importance) for rs, s in rows]
        target_type, target_name, is_template = "role", role.name, role.is_template
    else:
        target = parse_job_description(body.job_description)
        if not target:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                                "No known skills were found in this job description")
        target_type, target_name, is_template = "job_description", body.title.strip() or "Job description", False

    confirmed, suggested = _profile(db, user)
    breakdown = compute_match(target, confirmed)
    wanted = {t.name for t in target}
    unconfirmed = sorted(n for n in suggested & wanted if n not in confirmed)
    explanation = build_explanation(target_name, breakdown, unconfirmed)

    if target_type == "job_description":
        jd_row = JobDescription(user_id=user.id, title=target_name, raw_text=body.job_description)
        db.add(jd_row)
        db.flush()
    payload = {"is_template": is_template, "explanation": explanation, "unconfirmed": unconfirmed,
               "breakdown": breakdown}
    result = MatchResult(user_id=user.id, target_type=target_type,
                         role_id=body.role_id, job_description_id=jd_row.id if jd_row else None,
                         target_name=target_name, score=breakdown["score"],
                         formula_version=breakdown["formula_version"], result_json=json.dumps(payload))
    db.add(result)
    db.commit()
    return _match_out(result)


def _match_out(m: MatchResult) -> MatchOut:
    payload = json.loads(m.result_json)
    return MatchOut(id=m.id, target_type=m.target_type, target_name=m.target_name, score=m.score,
                    formula_version=m.formula_version, created_at=m.created_at, **payload)


@router.get("/matches", response_model=list[MatchSummary])
def list_matches(user: User = Depends(require_consent), db: Session = Depends(get_db)):
    return db.scalars(select(MatchResult).where(MatchResult.user_id == user.id)
                      .order_by(MatchResult.id.desc())).all()


@router.get("/matches/{match_id}", response_model=MatchOut)
def get_match(match_id: int, user: User = Depends(require_consent), db: Session = Depends(get_db)):
    m = db.get(MatchResult, match_id)
    if m is None or m.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Match not found")
    return _match_out(m)
