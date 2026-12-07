import pytest

from app.engine.roadmap import NoGapsError, NoResourcesError, build_plan
from app.engine.scoring import TargetSkill, compute_match
from app.services.resources_data import ResourceEntry

R, P = "required", "preferred"


def E(skill, kind, hours):
    return ResourceEntry(skill, kind, hours, f"{skill} {kind}", "https://example.com", "Done when: ok", False)


LIB = {"X": [E("X", "learn", 8), E("X", "project", 6)],
       "Z": [E("Z", "learn", 5), E("Z", "project", 4)]}  # Y has no resources


def breakdown():
    # X missing (required), Y missing (preferred), Z listed (required) -> score 26
    t = [TargetSkill("X", R), TargetSkill("Y", P), TargetSkill("Z", R)]
    return compute_match(t, {"Z": "listed"})


def test_steps_follow_gap_priority_and_skip_learning_for_listed_skills():
    plan = build_plan(breakdown(), LIB, 6)
    assert [(s["skill"], s["step_type"]) for s in plan["steps"]] == [
        ("X", "learn"), ("X", "project"), ("Z", "project")]   # Z is already listed: project only
    assert plan["uncovered"] == ["Y"]


def test_weeks_follow_cumulative_hours():
    plan = build_plan(breakdown(), LIB, 6)   # cumulative 8, 14, 18 hours
    assert [s["week"] for s in plan["steps"]] == [2, 3, 3]
    assert plan["total_hours"] == 18 and plan["total_weeks"] == 3
    assert [s["week"] for s in build_plan(breakdown(), LIB, 20)["steps"]] == [1, 1, 1]
    assert [s["week"] for s in build_plan(breakdown(), LIB, 2)["steps"]] == [4, 7, 9]


def test_gain_estimates_are_hand_computed():
    got = {s["skill"]: (s["gain_if_project_backed"], s["gain_if_verified"])
           for s in build_plan(breakdown(), LIB, 6)["skills"]}
    # baseline 26. Project-backed: X 4.2/7=60 (+34), Z 2.4/7=34 (+8), Y 2.6/7=37 (+11).
    assert got == {"X": (34, 43), "Z": (8, 17), "Y": (11, 14)}


def test_plan_is_deterministic():
    first = build_plan(breakdown(), LIB, 6)
    assert all(build_plan(breakdown(), LIB, 6) == first for _ in range(20))


def test_no_gaps_and_no_resources_are_reported():
    perfect = compute_match([TargetSkill("A", R)], {"A": "verified"})
    with pytest.raises(NoGapsError):
        build_plan(perfect, LIB, 6)
    with pytest.raises(NoResourcesError) as e:
        build_plan(breakdown(), {}, 6)
    assert e.value.uncovered == ["X", "Z", "Y"]


def test_project_backed_skills_need_verification_not_more_projects():
    t = [TargetSkill("A", R), TargetSkill("X", R)]
    b = compute_match(t, {"A": "project_backed"})
    plan = build_plan(b, {**LIB, "A": [E("A", "project", 3)]}, 6)
    assert plan["verify_only"] == ["A"] and {s["skill"] for s in plan["steps"]} == {"X"}
    with pytest.raises(NoResourcesError) as e:
        build_plan(compute_match([TargetSkill("A", R)], {"A": "project_backed"}), LIB, 6)
    assert e.value.uncovered == [] and e.value.verify_only == ["A"]


def test_bad_hours_rejected():
    with pytest.raises(ValueError):
        build_plan(breakdown(), LIB, 0)
