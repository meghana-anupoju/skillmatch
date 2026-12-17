import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.core.config import get_settings
from app.models.verification import VerificationAttempt
from tests.conftest import login, login_with_consent


def key(client, attempt_id):
    with client.app.state.Session() as db:
        return [e["correct_pos"] for e in json.loads(db.get(VerificationAttempt, attempt_id).questions_json)]


def submit(client, h, attempt_id, n_correct, expect=200):
    answers = [{"number": i, "choice": p if i <= n_correct else (p + 1) % 4}
               for i, p in enumerate(key(client, attempt_id), start=1)]
    r = client.post(f"/verification/{attempt_id}/submit", headers=h, json={"answers": answers})
    assert r.status_code == expect, r.text
    return r.json()


def start(client, h, skill="Python"):
    return client.post("/verification/start", headers=h, json={"skill": skill})


def age(client, attempt_id, **delta):
    with client.app.state.Session() as db:
        a = db.get(VerificationAttempt, attempt_id)
        for field, d in delta.items():
            setattr(a, field, datetime.now(timezone.utc) + d)
        db.commit()


def test_requires_auth_and_consent(client):
    assert client.get("/verification/skills").status_code == 401
    h = login(client)
    assert client.get("/verification/skills", headers=h).status_code == 403
    assert start(client, h).status_code == 403


def test_skills_listing(client):
    h = login_with_consent(client)
    got = {s["skill"]: s for s in client.get("/verification/skills", headers=h).json()}
    assert set(got) == {"Python", "SQL", "JavaScript", "Machine Learning"}
    assert all(s["available"] and not s["verified"] and s["total_questions"] == 30 for s in got.values())
    assert all(s["reviewed_questions"] == 0 for s in got.values())


def test_unreviewed_questions_are_not_served_in_production_mode(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "verification_allow_unreviewed", False)
    h = login_with_consent(client)
    assert not any(s["available"] for s in client.get("/verification/skills", headers=h).json())
    r = start(client, h)
    assert r.status_code == 409 and "not been reviewed" in r.json()["detail"]


def test_start_hides_the_answers(client):
    h = login_with_consent(client)
    r = start(client, h)
    assert r.status_code == 201
    body = r.json()
    assert len(body["questions"]) == 5 and all(len(q["options"]) == 4 for q in body["questions"])
    assert set(body) == {"attempt_id", "skill", "expires_at", "time_limit_minutes", "pass_correct", "questions"}
    for q in body["questions"]:   # only these fields are ever sent before submission
        assert set(q) == {"number", "text", "code", "options"}
    exp = datetime.fromisoformat(body["expires_at"].replace("Z", "+00:00"))
    assert 9 * 60 < (exp - datetime.now(timezone.utc)).total_seconds() <= 10 * 60 + 5


def test_only_four_skills_can_be_verified_and_aliases_resolve(client):
    h = login_with_consent(client)
    assert start(client, h, "Docker").status_code == 422
    assert start(client, h, "Underwater").status_code == 422
    assert start(client, h, "js").json()["skill"] == "JavaScript"


def test_starting_again_returns_the_same_attempt_so_questions_cannot_be_rerolled(client):
    h = login_with_consent(client)
    a, b = start(client, h).json(), start(client, h).json()
    assert a["attempt_id"] == b["attempt_id"] and a["questions"] == b["questions"]


def test_pass_gives_a_verified_badge(client):
    h = login_with_consent(client)
    res = submit(client, h, start(client, h).json()["attempt_id"], 5)
    assert res["passed"] and res["badge_earned"] and res["correct"] == 5 and res["review"] == []
    skills = {s["skill"]: s for s in client.get("/profile/skills", headers=h).json()}
    assert skills["Python"]["evidence_level"] == "verified" and skills["Python"]["status"] == "confirmed"
    assert [b["skill"] for b in client.get("/verification/badges", headers=h).json()] == ["Python"]
    assert {s["skill"]: s["verified"] for s in client.get("/verification/skills", headers=h).json()}["Python"]


def test_pass_mark_four_of_five_passes_and_three_fails(client):
    h = login_with_consent(client)
    assert submit(client, h, start(client, h, "SQL").json()["attempt_id"], 4)["passed"] is True
    r = submit(client, h, start(client, h, "JavaScript").json()["attempt_id"], 3)
    assert r["passed"] is False and r["badge_earned"] is False and len(r["review"]) == 2


def test_failed_attempt_shows_explanations_then_enforces_a_cooldown(client):
    h = login_with_consent(client)
    attempt = start(client, h).json()["attempt_id"]
    res = submit(client, h, attempt, 0)
    assert not res["passed"] and len(res["review"]) == 5
    assert all(x["correct_answer"] and x["why"] for x in res["review"])
    assert 23 * 3600 < res["retry_after_seconds"] <= 24 * 3600
    assert "badge" not in {s["skill"] for s in client.get("/verification/badges", headers=h).json()}
    r = start(client, h)
    assert r.status_code == 429 and int(r.headers["Retry-After"]) > 23 * 3600
    age(client, attempt, ended_at=timedelta(hours=-25))               # a day has passed
    again = start(client, h)
    assert again.status_code == 201 and again.json()["attempt_id"] != attempt


def test_cooldown_is_per_skill(client):
    h = login_with_consent(client)
    submit(client, h, start(client, h, "Python").json()["attempt_id"], 0)
    assert start(client, h, "SQL").status_code == 201


def test_an_attempt_can_only_be_submitted_once(client):
    h = login_with_consent(client)
    attempt = start(client, h).json()["attempt_id"]
    submit(client, h, attempt, 0)
    submit(client, h, attempt, 5, expect=409)


def test_late_submission_is_refused_and_counts_as_a_failed_attempt(client):
    h = login_with_consent(client)
    attempt = start(client, h).json()["attempt_id"]
    age(client, attempt, expires_at=timedelta(minutes=-5))
    submit(client, h, attempt, 5, expect=410)
    with client.app.state.Session() as db:
        assert db.get(VerificationAttempt, attempt).status == "expired"
    assert start(client, h).status_code == 429
    assert "badge" not in client.get("/verification/badges", headers=h).text


def test_submission_inside_the_grace_period_is_accepted(client):
    h = login_with_consent(client)
    attempt = start(client, h).json()["attempt_id"]
    age(client, attempt, expires_at=timedelta(seconds=-5))              # 5 s late, grace is 20 s
    assert submit(client, h, attempt, 5)["passed"] is True


def test_bad_answer_payloads_are_rejected(client):
    h = login_with_consent(client)
    attempt = start(client, h).json()["attempt_id"]
    url = f"/verification/{attempt}/submit"
    for bad in ([{"number": 1, "choice": 4}], [{"number": 0, "choice": 1}], [{"number": 9, "choice": 1}],
                [{"number": 1, "choice": 0}, {"number": 1, "choice": 1}]):
        assert client.post(url, headers=h, json={"answers": bad}).status_code == 422
    assert client.post(url, headers=h, json={"answers": []}).status_code == 200   # all unanswered = fail


def test_attempts_are_private(client):
    ha = login_with_consent(client, "token-alice-0001")
    hb = login_with_consent(client, "token-bob-000001")
    attempt = start(client, ha).json()["attempt_id"]
    r = client.post(f"/verification/{attempt}/submit", headers=hb, json={"answers": []})
    assert r.status_code == 404
    assert start(client, hb).json()["attempt_id"] != attempt
    submit(client, ha, attempt, 5)
    assert client.get("/verification/badges", headers=hb).json() == []


def test_cannot_retake_a_skill_you_already_hold(client):
    h = login_with_consent(client)
    submit(client, h, start(client, h).json()["attempt_id"], 5)
    r = start(client, h)
    assert r.status_code == 409 and "already hold" in r.json()["detail"]


def test_passing_overrides_an_earlier_rejection(client):
    h = login_with_consent(client)
    sid = client.post("/profile/skills", headers=h, json={"skill": "Python"}).json()["id"]
    client.patch(f"/profile/skills/{sid}", headers=h, json={"status": "rejected"})
    submit(client, h, start(client, h).json()["attempt_id"], 5)
    got = {s["skill"]: s for s in client.get("/profile/skills", headers=h).json()}["Python"]
    assert got["status"] == "confirmed" and got["evidence_level"] == "verified"


def test_a_verified_skill_raises_the_match_score_exactly_by_the_formula(client):
    h = login_with_consent(client)
    client.post("/profile/skills", headers=h, json={"skill": "Python"})   # confirmed, listed
    rid = next(r["id"] for r in client.get("/roles", headers=h).json() if r["name"] == "Data Analyst")
    before = client.post("/matches", headers=h, json={"role_id": rid}).json()["score"]
    submit(client, h, start(client, h).json()["attempt_id"], 5)
    after = client.post("/matches", headers=h, json={"role_id": rid}).json()["score"]
    # 24 possible points. Listed Python: 3 x 0.6 = 1.8 -> 7.5 -> 8. Verified: 3 x 1.0 = 3 -> 12.5 -> 13.
    assert (before, after) == (8, 13)


def test_reanalysing_a_resume_never_downgrades_a_verified_skill(client):
    h = login_with_consent(client)
    submit(client, h, start(client, h).json()["attempt_id"], 5)
    rid = client.post("/resumes/text", headers=h, json={"text": "SKILLS\nPython, SQL\n" + "x" * 60}).json()["id"]
    client.post(f"/resumes/{rid}/analyze", headers=h)
    got = {s["skill"]: s for s in client.get("/profile/skills", headers=h).json()}["Python"]
    assert got["evidence_level"] == "verified" and got["status"] == "confirmed"


def test_delete_account_removes_attempts(client):
    ha = login_with_consent(client, "token-alice-0001")
    hb = login_with_consent(client, "token-bob-000001")
    start(client, ha)
    start(client, hb)
    assert client.delete("/account", headers=ha).status_code == 204
    with client.app.state.Session() as db:
        assert db.scalar(select(func.count()).select_from(VerificationAttempt)) == 1


def test_expiry_time_always_carries_a_timezone_even_when_the_database_drops_it(client):
    """SQLite stores times without a timezone. A phone must still read them as UTC."""
    h = login_with_consent(client)
    first = start(client, h).json()
    again = start(client, h).json()                       # re-read from the database
    for body in (first, again):
        assert body["expires_at"].endswith("Z") or body["expires_at"].endswith("+00:00")
    assert first["expires_at"] == again["expires_at"]
