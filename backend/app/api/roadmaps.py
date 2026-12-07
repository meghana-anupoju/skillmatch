import json

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_consent
from app.db import get_db
from app.engine.roadmap import NoGapsError, NoResourcesError, build_plan
from app.models.role import MatchResult
from app.models.roadmap import Roadmap, RoadmapStep
from app.models.user import User
from app.schemas.roadmap import (Progress, ResourceOut, RoadmapOut, RoadmapRequest, SkillPlanOut,
                                 StepOut, StepStatusUpdate)
from app.services.resources_data import get_library
from app.services.taxonomy import get_taxonomy

router = APIRouter(tags=["roadmaps"])

NOTE = ("Gains are estimates. Finishing a step does not change your score by itself: the score rises when "
        "the skill is backed by a project in your resume (add it, re-analyze, confirm) or verified. "
        "Resources are unreviewed suggestions.")


def _roadmap_out(db: Session, rm: Roadmap) -> RoadmapOut:
    steps = db.scalars(select(RoadmapStep).where(RoadmapStep.roadmap_id == rm.id)
                       .order_by(RoadmapStep.order_index)).all()
    match = db.get(MatchResult, rm.match_id)
    plan = json.loads(rm.plan_json)
    done = sum(s.status == "done" for s in steps)
    return RoadmapOut(
        id=rm.id, match_id=rm.match_id, target_name=match.target_name, hours_per_week=rm.hours_per_week,
        total_hours=rm.total_hours, total_weeks=rm.total_weeks,
        progress=Progress(done=done, total=len(steps), percent=round(100 * done / len(steps)) if steps else 0),
        steps=[StepOut(id=s.id, order=s.order_index, week=s.week, skill=s.skill, step_type=s.step_type,
                       title=s.title, url=s.url, est_hours=s.est_hours, description=s.description,
                       reviewed=s.reviewed, status=s.status) for s in steps],
        skills=[SkillPlanOut(**p) for p in plan["skills"]], uncovered=plan["uncovered"], verify_only=plan.get("verify_only", []), note=NOTE,
        created_at=rm.created_at)


def _owned_match(db: Session, user: User, match_id: int) -> MatchResult:
    m = db.get(MatchResult, match_id)
    if m is None or m.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Match not found")
    return m


@router.post("/matches/{match_id}/roadmap", response_model=RoadmapOut)
def create_roadmap(match_id: int, body: RoadmapRequest | None = None, user: User = Depends(require_consent),
                   db: Session = Depends(get_db)):
    """Create the study plan for a match (one plan per match). Calling again returns the existing plan."""
    match = _owned_match(db, user, match_id)
    existing = db.scalar(select(Roadmap).where(Roadmap.match_id == match.id))
    if existing is not None:
        return _roadmap_out(db, existing)
    hpw = (body or RoadmapRequest()).hours_per_week
    breakdown = json.loads(match.result_json)["breakdown"]
    try:
        plan = build_plan(breakdown, get_library(), hpw)
    except NoGapsError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "This match has no gaps to plan for")
    except NoResourcesError as exc:
        if exc.uncovered:
            msg = f"No curated resources exist yet for: {', '.join(exc.uncovered)}"
        else:
            msg = ("Your top gaps are already backed by projects and now need verification, "
                   "which is not available yet")
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, msg)
    rm = Roadmap(user_id=user.id, match_id=match.id, hours_per_week=hpw, total_hours=plan["total_hours"],
                 total_weeks=plan["total_weeks"],
                 plan_json=json.dumps({"skills": plan["skills"], "uncovered": plan["uncovered"],
                                   "verify_only": plan["verify_only"]}))
    db.add(rm)
    db.flush()
    for s in plan["steps"]:
        db.add(RoadmapStep(roadmap_id=rm.id, order_index=s["order"], week=s["week"], skill=s["skill"],
                           step_type=s["step_type"], title=s["title"], url=s["url"],
                           est_hours=s["est_hours"], description=s["description"], reviewed=s["reviewed"]))
    db.commit()
    return _roadmap_out(db, rm)


@router.get("/roadmaps", response_model=list[RoadmapOut])
def list_roadmaps(user: User = Depends(require_consent), db: Session = Depends(get_db)):
    rms = db.scalars(select(Roadmap).where(Roadmap.user_id == user.id).order_by(Roadmap.id.desc())).all()
    return [_roadmap_out(db, r) for r in rms]


@router.get("/roadmaps/{roadmap_id}", response_model=RoadmapOut)
def get_roadmap(roadmap_id: int, user: User = Depends(require_consent), db: Session = Depends(get_db)):
    rm = db.get(Roadmap, roadmap_id)
    if rm is None or rm.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Roadmap not found")
    return _roadmap_out(db, rm)


@router.patch("/roadmap-steps/{step_id}", response_model=RoadmapOut)
def update_step(step_id: int, body: StepStatusUpdate, user: User = Depends(require_consent),
                db: Session = Depends(get_db)):
    step = db.get(RoadmapStep, step_id)
    rm = db.get(Roadmap, step.roadmap_id) if step else None
    if step is None or rm.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Step not found")
    step.status = body.status
    db.commit()
    return _roadmap_out(db, rm)


@router.get("/resources", response_model=list[ResourceOut])
def list_resources(skill: str = Query(min_length=1, max_length=100), user: User = Depends(get_current_user)):
    sd = get_taxonomy().resolve(skill)
    if sd is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown skill")
    return [ResourceOut(skill=e.skill, kind=e.kind, est_hours=e.hours, title=e.title, url=e.url or None,
                        description=e.description, reviewed=e.reviewed)
            for e in get_library().get(sd.name, [])]
