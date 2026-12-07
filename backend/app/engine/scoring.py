"""Deterministic match scoring (brief Section 7). Pure code: no database, no LLM, no randomness.

Score = 100 x sum(weight x credit) / sum(weight), rounded half-up, using exact fractions so the
same input always gives the same number on every machine.
"""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction

FORMULA_VERSION = "1.0.0"
WEIGHT = {"required": 3, "preferred": 1}
CREDIT = {"verified": Fraction(1), "project_backed": Fraction(4, 5), "listed": Fraction(3, 5)}


@dataclass(frozen=True)
class TargetSkill:
    name: str
    importance: str  # "required" | "preferred"


def _round_half_up(x: Fraction) -> int:
    return int((x + Fraction(1, 2)) // 1)


def _score(earned: Fraction, possible: Fraction) -> int:
    return _round_half_up(Fraction(100) * earned / possible)


def compute_match(target: Iterable[TargetSkill], profile: Mapping[str, str]) -> dict:
    """profile maps a skill name to its evidence level (only skills the user CONFIRMED)."""
    items: dict[str, str] = {}
    for t in target:
        if t.importance not in WEIGHT:
            raise ValueError(f"Unknown importance: {t.importance}")
        if items.get(t.name) != "required":  # required wins if a skill appears twice
            items[t.name] = t.importance
    if not items:
        raise ValueError("The target has no skills")

    rows, earned, possible = [], Fraction(0), Fraction(0)
    gaps_raw = []
    for name in sorted(items, key=lambda n: (n.lower(), n)):
        importance = items[name]
        weight = WEIGHT[importance]
        evidence = profile.get(name)
        credit = CREDIT[evidence] if evidence in CREDIT else Fraction(0)
        pts = weight * credit
        earned += pts
        possible += weight
        rows.append({"skill": name, "importance": importance, "weight": weight,
                     "evidence_level": evidence if credit > 0 else None,
                     "status": "matched" if credit > 0 else "missing",
                     "credit": float(credit), "points": float(pts), "max_points": weight})
        gap = weight * (1 - credit)
        if gap > 0:
            gaps_raw.append((name, importance, weight, credit, gap))

    score = _score(earned, possible)
    gaps_raw.sort(key=lambda g: (-g[4], g[0].lower(), g[0]))
    gaps = [{"skill": n, "importance": imp, "gap_type": "missing" if credit == 0 else "strengthen",
             "priority": float(gap),
             "gain_if_verified": _score(earned + gap, possible) - score}
            for n, imp, _w, credit, gap in gaps_raw]

    matched = [r for r in rows if r["status"] == "matched"]
    req = [r for r in rows if r["importance"] == "required"]
    pref = [r for r in rows if r["importance"] == "preferred"]
    return {
        "formula_version": FORMULA_VERSION,
        "score": score,
        "earned_points": float(earned),
        "possible_points": int(possible),
        "counts": {
            "total": len(rows), "matched": len(matched), "missing": len(rows) - len(matched),
            "required_total": len(req), "required_matched": sum(r["status"] == "matched" for r in req),
            "preferred_total": len(pref), "preferred_matched": sum(r["status"] == "matched" for r in pref),
        },
        "skills": rows,
        "gaps": gaps,
    }
