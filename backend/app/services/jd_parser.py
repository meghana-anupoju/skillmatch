"""Turn a pasted job description into target skills with importance (required or preferred)."""
import re

from app.engine.scoring import TargetSkill
from app.services.skill_extractor import extract_skills

_HEADINGS = {
    "ignore": ["about us", "about the company", "company overview", "benefits", "perks", "what we offer",
               "why join us", "how to apply", "equal opportunity", "compensation", "salary", "about the team"],
    "preferred": ["preferred qualifications", "preferred skills", "preferred", "nice to have", "good to have",
                  "bonus", "bonus points", "plus points", "desirable", "optional skills", "added advantage"],
    "required": ["requirements", "required skills", "required qualifications", "must have", "must-have",
                 "minimum qualifications", "qualifications", "skills", "technical skills", "what you need",
                 "what you'll need", "you have", "who you are", "key skills", "eligibility",
                 "responsibilities", "what you will do", "what you'll do", "role"],
}
_HEADING_MODE = {h: mode for mode, hs in _HEADINGS.items() for h in hs}
_PREFERRED_CUE = re.compile(
    r"\b(nice[- ]to[- ]have|good[- ]to[- ]have|preferred|bonus|(?:is|are)? ?a plus|added advantage|desirable|optional)\b", re.I)
_REQUIRED_CUE = re.compile(
    r"\b(must[- ]have|must|required|mandatory|essential|strong (?:knowledge|understanding)|proficien(?:t|cy))\b", re.I)
_BULLET = re.compile(r"^[\s\-\*\u2022\u25cf\d\.\)]+")


def _line_importance(line: str, mode: str) -> str:
    if _PREFERRED_CUE.search(line):
        return "preferred"
    if _REQUIRED_CUE.search(line):
        return "required"
    return mode


def parse_job_description(text: str) -> list[TargetSkill]:
    mode, section = "required", "other"
    found: dict[str, str] = {}
    for raw in text.replace("\r", "\n").split("\n"):
        line = raw.strip()
        if not line:
            continue
        plain = _BULLET.sub("", line).strip().rstrip(":").strip().lower()
        if len(plain.split()) <= 7 and plain in _HEADING_MODE:
            mode = _HEADING_MODE[plain]
            section = "skills" if "skill" in plain or plain in ("requirements", "qualifications") else "other"
            continue
        if mode == "ignore":
            continue
        importance = _line_importance(line, mode)
        for e in extract_skills(line, default_section=section):
            if found.get(e.name) != "required":
                found[e.name] = importance
    return [TargetSkill(n, imp) for n, imp in sorted(found.items())]
