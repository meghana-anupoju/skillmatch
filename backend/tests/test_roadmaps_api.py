from sqlalchemy import func, select

from app.models.roadmap import Roadmap, RoadmapStep
from tests.conftest import login, login_with_consent


def setup_match(client, h, skills=("Python",), role="Data Analyst"):
    for s in skills:
        assert client.post("/profile/skills", headers=h, json={"skill": s}).status_code == 201
    rid = next(r["id"] for r in client.get("/roles", headers=h).json() if r["name"] == role)
    return client.post("/matches", headers=h, json={"role_id": rid}).json()


def test_requires_auth_and_consent(client):
    assert client.post("/matches/1/roadmap").status_code == 401
    h = login(client)
    assert client.post("/matches/1/roadmap", headers=h).status_code == 403
    assert client.get("/roadmaps", headers=h).status_code == 403


def test_roadmap_for_top_three_gaps_hand_computed(client):
    h = login_with_consent(client)
    m = setup_match(client, h)   # only Python (listed). Top gaps (ties alphabetical): Data Analysis,
    r = client.post(f"/matches/{m['id']}/roadmap", headers=h, json={"hours_per_week": 6})  # Data Visualization, Excel
    assert r.status_code == 200, r.text
    rm = r.json()
    assert [(s["skill"], s["step_type"]) for s in rm["steps"]] == [
        ("Data Analysis", "learn"), ("Data Analysis", "project"),
        ("Data Visualization", "learn"), ("Data Visualization", "project"),
        ("Excel", "learn"), ("Excel", "project")]
    assert rm["total_hours"] == 10 + 10 + 6 + 5 + 6 + 5 == 42 and rm["total_weeks"] == 7
    assert rm["steps"][0]["week"] == 2 and rm["steps"][-1]["week"] == 7
    assert rm["progress"] == {"done": 0, "total": 6, "percent": 0}
    assert all(not s["reviewed"] for s in rm["steps"])
    assert "estimates" in rm["note"] and "Resources are unreviewed" in rm["note"]


def test_creating_twice_returns_the_same_plan(client):
    h = login_with_consent(client)
    m = setup_match(client, h)
    a = client.post(f"/matches/{m['id']}/roadmap", headers=h, json={"hours_per_week": 6}).json()
    b = client.post(f"/matches/{m['id']}/roadmap", headers=h, json={"hours_per_week": 20}).json()
    assert a["id"] == b["id"] and b["hours_per_week"] == 6
    assert len(client.get("/roadmaps", headers=h).json()) == 1


def test_hours_per_week_is_validated(client):
    h = login_with_consent(client)
    m = setup_match(client, h)
    for bad in (0, 41, -3):
        assert client.post(f"/matches/{m['id']}/roadmap", headers=h, json={"hours_per_week": bad}).status_code == 422
    assert client.post(f"/matches/{m['id']}/roadmap", headers=h).status_code == 200   # default 6


def test_progress_updates_but_the_match_score_does_not(client):
    h = login_with_consent(client)
    m = setup_match(client, h)
    rm = client.post(f"/matches/{m['id']}/roadmap", headers=h).json()
    first = rm["steps"][0]["id"]
    r = client.patch(f"/roadmap-steps/{first}", headers=h, json={"status": "done"}).json()
    assert r["progress"] == {"done": 1, "total": 6, "percent": 17}
    for s in rm["steps"]:
        client.patch(f"/roadmap-steps/{s['id']}", headers=h, json={"status": "done"})
    assert client.get(f"/roadmaps/{rm['id']}", headers=h).json()["progress"]["percent"] == 100
    assert client.get(f"/matches/{m['id']}", headers=h).json()["score"] == m["score"]   # finishing steps is not evidence


def test_step_status_is_validated(client):
    h = login_with_consent(client)
    rm = client.post(f"/matches/{setup_match(client, h)['id']}/roadmap", headers=h).json()
    sid = rm["steps"][0]["id"]
    assert client.patch(f"/roadmap-steps/{sid}", headers=h, json={"status": "finished"}).status_code == 422
    assert client.patch(f"/roadmap-steps/{sid}", headers=h, json={"status": "in_progress"}).status_code == 200


def test_roadmaps_are_private(client):
    ha = login_with_consent(client, "token-alice-0001")
    hb = login_with_consent(client, "token-bob-000001")
    m = setup_match(client, ha)
    rm = client.post(f"/matches/{m['id']}/roadmap", headers=ha).json()
    assert client.post(f"/matches/{m['id']}/roadmap", headers=hb).status_code == 404
    assert client.get(f"/roadmaps/{rm['id']}", headers=hb).status_code == 404
    assert client.patch(f"/roadmap-steps/{rm['steps'][0]['id']}", headers=hb, json={"status": "done"}).status_code == 404
    assert client.get("/roadmaps", headers=hb).json() == []
    assert client.get(f"/roadmaps/{rm['id']}", headers=ha).json()["progress"]["done"] == 0


def test_job_post_with_no_curated_resources_is_reported_honestly(client):
    h = login_with_consent(client)
    jd = "Requirements:\n- Strong knowledge of Apache Kafka and Cassandra for streaming pipelines\n"
    m = client.post("/matches", headers=h, json={"job_description": jd}).json()
    r = client.post(f"/matches/{m['id']}/roadmap", headers=h)
    assert r.status_code == 422 and "No curated resources exist yet for" in r.json()["detail"]
    assert "Apache Kafka" in r.json()["detail"]


def test_resources_endpoint(client):
    h = login(client)
    got = client.get("/resources?skill=postgres", headers=h).json()
    assert {g["kind"] for g in got} == {"learn", "project"} and all(g["skill"] == "PostgreSQL" for g in got)
    assert client.get("/resources?skill=Cassandra", headers=h).json() == []
    assert client.get("/resources?skill=Underwater", headers=h).status_code == 404
    assert client.get("/resources?skill=SQL").status_code == 401


def test_delete_account_removes_roadmaps_and_steps(client):
    ha = login_with_consent(client, "token-alice-0001")
    hb = login_with_consent(client, "token-bob-000001")
    for h in (ha, hb):
        client.post(f"/matches/{setup_match(client, h)['id']}/roadmap", headers=h)
    assert client.delete("/account", headers=ha).status_code == 204
    with client.app.state.Session() as db:
        assert db.scalar(select(func.count()).select_from(Roadmap)) == 1
        assert db.scalar(select(func.count()).select_from(RoadmapStep)) == 6
    assert len(client.get("/roadmaps", headers=hb).json()) == 1
