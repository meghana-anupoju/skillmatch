import json

from sqlalchemy import func, select

from app.models.role import JobDescription, MatchResult
from tests.conftest import login, login_with_consent

JD = ("Data Analyst Intern\n\nAbout Us\nWe use Kubernetes and Go internally. Go ahead and apply!\n\n"
      "Requirements:\n- Strong knowledge of SQL and Python\n- Experience with Excel and Power BI\n"
      "- Skills: R, Statistics\n\nNice to have:\n- Tableau\n- Docker is a plus\n\nBenefits\nAzure credits.\n")
CV = "SKILLS\nPython, SQL\nPROJECTS\n- Built dashboards with Python and SQL.\nEDUCATION\nB.Tech CSE 2027 CGPA 7.5\n"


def confirm(client, h, *names):
    for n in names:
        assert client.post("/profile/skills", headers=h, json={"skill": n}).status_code == 201


def role_id(client, h, name):
    return next(r["id"] for r in client.get("/roles", headers=h).json() if r["name"] == name)


def test_requires_auth_and_consent(client):
    assert client.get("/roles").status_code == 401
    h = login(client)
    assert client.get("/roles", headers=h).status_code == 403
    assert client.post("/matches", headers=h, json={"role_id": 1}).status_code == 403


def test_roles_are_labelled_as_templates(client):
    h = login_with_consent(client)
    roles = client.get("/roles", headers=h).json()
    assert len(roles) == 6 and all(r["is_template"] for r in roles)
    assert all("not a live job listing" in r["note"] for r in roles)
    assert client.get("/roles/99999", headers=h).status_code == 404


def test_role_match_hand_computed(client):
    h = login_with_consent(client)
    confirm(client, h, "SQL", "Excel", "Python")
    m = client.post("/matches", headers=h, json={"role_id": role_id(client, h, "Data Analyst")}).json()
    # 3 required skills x 3 x 0.6 = 5.4 of 24 points = 22.5 -> rounds half-up to 23
    assert m["score"] == 23 and m["is_template"] is True
    assert m["breakdown"]["counts"]["required_matched"] == 3
    assert m["explanation"]["headline"] == "Your match for Data Analyst is 23 out of 100."


def test_suggested_skills_do_not_count_but_are_reported(client):
    h = login_with_consent(client)
    rid = client.post("/resumes/text", headers=h, json={"text": CV}).json()["id"]
    client.post(f"/resumes/{rid}/analyze", headers=h)
    m = client.post("/matches", headers=h, json={"role_id": role_id(client, h, "Data Analyst")}).json()
    assert m["score"] == 0
    assert m["unconfirmed"] == ["Python", "SQL"]
    assert "not confirmed yet" in m["explanation"]["unconfirmed"]


def test_job_description_match(client):
    h = login_with_consent(client)
    confirm(client, h, "Python", "SQL")
    m = client.post("/matches", headers=h, json={"job_description": JD, "title": "Acme analyst"}).json()
    by = {s["skill"]: s for s in m["breakdown"]["skills"]}
    assert set(by) == {"Docker", "Excel", "Power BI", "Python", "R", "SQL", "Statistics", "Tableau"}
    assert by["Docker"]["importance"] == "preferred" and by["R"]["importance"] == "required"
    assert m["score"] == 18 and m["is_template"] is False and m["target_name"] == "Acme analyst"


def test_match_input_validation(client):
    h = login_with_consent(client)
    assert client.post("/matches", headers=h, json={}).status_code == 422
    assert client.post("/matches", headers=h, json={"role_id": 1, "job_description": JD}).status_code == 422
    assert client.post("/matches", headers=h, json={"job_description": "too short"}).status_code == 422
    assert client.post("/matches", headers=h, json={"role_id": 99999}).status_code == 404
    r = client.post("/matches", headers=h, json={"job_description": "We want a motivated, energetic person " * 3})
    assert r.status_code == 422 and "No known skills" in r.json()["detail"]


def test_same_input_gives_same_result(client):
    h = login_with_consent(client)
    confirm(client, h, "Python", "SQL", "Git")
    rid = role_id(client, h, "Backend Developer")
    a = client.post("/matches", headers=h, json={"role_id": rid}).json()
    b = client.post("/matches", headers=h, json={"role_id": rid}).json()
    for key in ("score", "breakdown", "explanation", "unconfirmed"):
        assert a[key] == b[key]


def test_a_saved_match_is_a_snapshot(client):
    h = login_with_consent(client)
    confirm(client, h, "Python")
    rid = role_id(client, h, "Data Analyst")
    first = client.post("/matches", headers=h, json={"role_id": rid}).json()
    confirm(client, h, "SQL", "Excel", "Statistics")
    assert client.get(f"/matches/{first['id']}", headers=h).json()["score"] == first["score"]
    assert client.post("/matches", headers=h, json={"role_id": rid}).json()["score"] > first["score"]


def test_matches_are_private(client):
    ha = login_with_consent(client, "token-alice-0001")
    hb = login_with_consent(client, "token-bob-000001")
    confirm(client, ha, "Python")
    m = client.post("/matches", headers=ha, json={"role_id": role_id(client, ha, "ML Engineer")}).json()
    assert client.get(f"/matches/{m['id']}", headers=hb).status_code == 404
    assert client.get("/matches", headers=hb).json() == []
    assert len(client.get("/matches", headers=ha).json()) == 1


def test_delete_account_removes_matches_and_job_descriptions(client):
    ha = login_with_consent(client, "token-alice-0001")
    hb = login_with_consent(client, "token-bob-000001")
    for h in (ha, hb):
        confirm(client, h, "Python")
        client.post("/matches", headers=h, json={"job_description": JD})
    assert client.delete("/account", headers=ha).status_code == 204
    with client.app.state.Session() as db:
        assert db.scalar(select(func.count()).select_from(MatchResult)) == 1
        assert db.scalar(select(func.count()).select_from(JobDescription)) == 1
    assert len(client.get("/matches", headers=hb).json()) == 1


def test_stored_breakdown_carries_formula_version(client):
    h = login_with_consent(client)
    confirm(client, h, "Python")
    m = client.post("/matches", headers=h, json={"role_id": role_id(client, h, "ML Engineer")}).json()
    assert m["formula_version"] == m["breakdown"]["formula_version"] == "1.0.0"
    with client.app.state.Session() as db:
        stored = json.loads(db.scalars(select(MatchResult)).first().result_json)
    assert stored["breakdown"]["score"] == m["score"]
