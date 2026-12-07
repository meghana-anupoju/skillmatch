import random
import re

from app.engine.explain import build_explanation
from app.engine.scoring import FORMULA_VERSION, TargetSkill, compute_match

import pytest

R, P = "required", "preferred"


def T(*pairs):
    return [TargetSkill(n, i) for n, i in pairs]


def test_empty_profile_scores_zero():
    assert compute_match(T(("A", R), ("B", P)), {})["score"] == 0


def test_all_verified_scores_100_all_listed_scores_60():
    target = T(("A", R), ("B", R), ("C", P))
    assert compute_match(target, {n: "verified" for n in "ABC"})["score"] == 100
    assert compute_match(target, {n: "listed" for n in "ABC"})["score"] == 60


def test_hand_computed_mixed_example():
    # A verified (3x1) + B listed (3x0.6) + C project-backed (1x0.8) = 5.6 of 7 -> 80
    r = compute_match(T(("A", R), ("B", R), ("C", P)),
                      {"A": "verified", "B": "listed", "C": "project_backed"})
    assert r["score"] == 80 and r["earned_points"] == pytest.approx(5.6) and r["possible_points"] == 7
    assert r["formula_version"] == FORMULA_VERSION


def test_rounds_half_up_not_bankers():
    # 1 of 8 points = 12.5 exactly. Python's round() would give 12; the formula says 13.
    target = T(("A", R), ("B", R), ("C", P), ("D", P))
    assert compute_match(target, {"C": "verified"})["score"] == 13


def test_required_wins_when_a_skill_appears_twice():
    r = compute_match(T(("A", P), ("A", R)), {"A": "verified"})
    assert r["possible_points"] == 3 and r["skills"][0]["importance"] == R


def test_unknown_evidence_and_unlisted_skills_give_no_credit():
    r = compute_match(T(("A", R)), {"A": "bogus", "Z": "verified"})
    assert r["score"] == 0 and r["skills"][0]["status"] == "missing"


def test_gap_ranking_and_gain_estimates():
    r = compute_match(T(("X", R), ("Y", P), ("Z", R)), {"Z": "listed"})
    assert r["score"] == 26
    assert [(g["skill"], g["gap_type"], g["gain_if_verified"]) for g in r["gaps"]] == [
        ("X", "missing", 43), ("Z", "strengthen", 17), ("Y", "missing", 14)]


def test_gap_ties_break_alphabetically_ignoring_case():
    r = compute_match(T(("beta", R), ("Alpha", R)), {})
    assert [g["skill"] for g in r["gaps"]] == ["Alpha", "beta"]


def test_verified_skills_have_no_gap():
    assert compute_match(T(("A", R)), {"A": "verified"})["gaps"] == []


def test_bad_input_is_rejected():
    with pytest.raises(ValueError):
        compute_match([], {})
    with pytest.raises(ValueError):
        compute_match(T(("A", "optional")), {})


def test_order_independent_and_repeatable():
    names = [f"S{i}" for i in range(12)]
    levels = ["verified", "project_backed", "listed", None]
    rng = random.Random(7)
    target = [TargetSkill(n, rng.choice([R, P])) for n in names]
    profile = {n: rng.choice(levels) for n in names if rng.random() < 0.7}
    profile = {k: v for k, v in profile.items() if v}
    reference = compute_match(target, profile)
    for seed in range(30):
        t2, items = target[:], list(profile.items())
        random.Random(seed).shuffle(t2)
        random.Random(seed + 100).shuffle(items)
        assert compute_match(t2, dict(items)) == reference


def test_explanation_only_uses_numbers_from_the_breakdown():
    target = T(("Python", R), ("SQL", R), ("Docker", P), ("Amazon S3", P))
    b = compute_match(target, {"Python": "verified", "SQL": "listed"})
    text = " ".join(build_explanation("Data Analyst", b, ["Docker", "Amazon S3"]).values())
    for n in [s["skill"] for s in b["skills"]] + ["Data Analyst"]:
        text = text.replace(n, "")                      # skill names may contain digits (S3)
    numbers = {int(x) for x in re.findall(r"\d+", text)}
    allowed = {100, b["score"], 2, *b["counts"].values(), *(g["gain_if_verified"] for g in b["gaps"])}
    assert numbers <= allowed, f"invented numbers: {numbers - allowed}"
    assert f"{b['score']} out of 100" in text


def test_explanation_for_empty_profile_asks_to_confirm_skills():
    b = compute_match(T(("A", R)), {})
    ex = build_explanation("X", b, ["A"])
    assert "no confirmed skills" in ex["coverage"] and "strengths" not in ex


def test_required_wins_in_either_order():
    for pairs in ([("A", R), ("A", P)], [("A", P), ("A", R)]):
        r = compute_match(T(*pairs), {"A": "verified"})
        assert r["possible_points"] == 3 and r["skills"][0]["importance"] == R
