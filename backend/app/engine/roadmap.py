"""Turn a match result into a study plan. Pure code: no database, no LLM, no randomness."""
import math

from app.engine.scoring import TargetSkill, compute_match
from app.services.resources_data import ResourceEntry

TOP_GAPS = 3


class NoGapsError(ValueError):
    pass


class NoResourcesError(ValueError):
    def __init__(self, uncovered: list[str], verify_only: list[str] | None = None):
        super().__init__("No curated resources exist yet for your top gaps")
        self.uncovered = uncovered
        self.verify_only = verify_only or []


def _first(entries: list[ResourceEntry], kind: str) -> ResourceEntry | None:
    return next((e for e in entries if e.kind == kind), None)


def build_plan(breakdown: dict, library: dict[str, list[ResourceEntry]], hours_per_week: int,
               top_n: int = TOP_GAPS) -> dict:
    if hours_per_week < 1:
        raise ValueError("hours_per_week must be at least 1")
    gaps = breakdown["gaps"][:top_n]
    if not gaps:
        raise NoGapsError("There are no gaps to plan for")

    rows = breakdown["skills"]
    target = [TargetSkill(r["skill"], r["importance"]) for r in rows]
    profile = {r["skill"]: r["evidence_level"] for r in rows if r["evidence_level"]}
    base = breakdown["score"]

    steps, skills, uncovered, verify_only, cumulative = [], [], [], [], 0
    for gap in gaps:
        name, gap_type = gap["skill"], gap["gap_type"]
        current = profile.get(name)
        if current == "project_backed":
            # Already backed by a project: only verification (a later phase) can raise the score.
            verify_only.append(name)
            skills.append({"skill": name, "gap_type": gap_type, "importance": gap["importance"],
                           "gain_if_project_backed": 0, "gain_if_verified": gap["gain_if_verified"],
                           "covered": False})
            continue
        entries = library.get(name, [])
        learn, project = _first(entries, "learn"), _first(entries, "project")
        chosen = []
        if gap_type == "missing" and learn:
            chosen.append(learn)
        if project:
            chosen.append(project)
        # How much the score would rise if this skill reached project-backed evidence.
        as_project = compute_match(target, {**profile, name: "project_backed"})["score"]
        gain_project = max(0, as_project - base)
        skills.append({"skill": name, "gap_type": gap_type, "importance": gap["importance"],
                       "gain_if_project_backed": gain_project,
                       "gain_if_verified": gap["gain_if_verified"], "covered": bool(chosen)})
        if not chosen:
            uncovered.append(name)
            continue
        for e in chosen:
            cumulative += e.hours
            steps.append({"order": len(steps) + 1, "week": math.ceil(cumulative / hours_per_week),
                          "skill": name, "step_type": e.kind, "title": e.title, "url": e.url or None,
                          "est_hours": e.hours, "description": e.description, "reviewed": e.reviewed})
    if not steps:
        raise NoResourcesError(uncovered, verify_only)
    return {"steps": steps, "skills": skills, "uncovered": uncovered, "verify_only": verify_only,
            "total_hours": cumulative, "total_weeks": steps[-1]["week"]}
