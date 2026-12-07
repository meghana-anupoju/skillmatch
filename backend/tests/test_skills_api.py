from tests.conftest import login, login_with_consent

CV1 = ("SKILLS\nPython, SQL, Docker\nPROJECTS\n- Built a resume analyzer using Python and FastAPI.\n"
       "EDUCATION\nB.Tech CSE 2027, CGPA 7.5\n")
CV2 = ("SKILLS\nPython, Docker, Git\nPROJECTS\n- Deployed services on Docker and Kubernetes.\n"
       "EDUCATION\nB.Tech CSE 2027, CGPA 7.5\n")


def add_resume(client, h, text):
    r = client.post("/resumes/text", headers=h, json={"text": text})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def analyze(client, h, rid):
    r = client.post(f"/resumes/{rid}/analyze", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def skill_map(client, h):
    return {s["skill"]: s for s in client.get("/profile/skills", headers=h).json()}


def test_requires_auth_and_consent(client):
    assert client.post("/resumes/1/analyze").status_code == 401
    assert client.get("/profile/skills").status_code == 401
    h = login(client)
    assert client.post("/resumes/1/analyze", headers=h).status_code == 403
    assert client.get("/profile/skills", headers=h).status_code == 403


def test_analyze_creates_suggestions(client):
    h = login_with_consent(client)
    res = analyze(client, h, add_resume(client, h, CV1))
    assert res["new"] == res["found"] >= 4 and res["kept_user_choice"] == 0
    skills = skill_map(client, h)
    assert skills["Python"]["status"] == "suggested"
    assert skills["Python"]["evidence_level"] == "project_backed"
    assert skills["Docker"]["evidence_level"] == "listed"
    assert 0 < skills["FastAPI"]["confidence"] <= 0.99


def test_cannot_analyze_someone_elses_resume(client):
    ha = login_with_consent(client, "token-alice-0001")
    hb = login_with_consent(client, "token-bob-000001")
    rid = add_resume(client, ha, CV1)
    assert client.post(f"/resumes/{rid}/analyze", headers=hb).status_code == 404


def test_confirmed_choice_survives_reanalysis(client):
    h = login_with_consent(client)
    rid = add_resume(client, h, CV1)
    analyze(client, h, rid)
    sk = skill_map(client, h)
    assert client.patch(f"/profile/skills/{sk['Python']['id']}", headers=h,
                        json={"status": "confirmed"}).status_code == 200
    res = analyze(client, h, rid)  # analyze the same resume again
    assert res["kept_user_choice"] >= 1 and res["new"] == 0
    assert skill_map(client, h)["Python"]["status"] == "confirmed"


def test_rejected_skill_is_not_resurrected(client):
    h = login_with_consent(client)
    rid = add_resume(client, h, CV1)
    analyze(client, h, rid)
    sid = skill_map(client, h)["Docker"]["id"]
    client.patch(f"/profile/skills/{sid}", headers=h, json={"status": "rejected"})
    analyze(client, h, rid)
    analyze(client, h, add_resume(client, h, CV2))
    assert skill_map(client, h)["Docker"]["status"] == "rejected"


def test_evidence_can_rise_but_never_fall(client):
    h = login_with_consent(client)
    analyze(client, h, add_resume(client, h, "SKILLS\nDocker, Python, SQL, Git, Linux\n" + "x" * 60))
    sid = skill_map(client, h)["Docker"]["id"]
    assert skill_map(client, h)["Docker"]["evidence_level"] == "listed"
    client.patch(f"/profile/skills/{sid}", headers=h, json={"status": "confirmed"})
    analyze(client, h, add_resume(client, h, CV2))                 # Docker used in a project
    assert skill_map(client, h)["Docker"]["evidence_level"] == "project_backed"
    analyze(client, h, add_resume(client, h, "SKILLS\nDocker, Python, SQL, Git\n" + "y" * 60))
    assert skill_map(client, h)["Docker"]["evidence_level"] == "project_backed"  # not downgraded
    assert skill_map(client, h)["Docker"]["status"] == "confirmed"


def test_suggested_skills_refresh_on_reanalysis(client):
    h = login_with_consent(client)
    rid = add_resume(client, h, CV1)
    first = analyze(client, h, rid)
    second = analyze(client, h, rid)
    assert second["new"] == 0 and second["updated"] == first["found"]
    assert len(skill_map(client, h)) == first["found"]  # no duplicates


def test_manual_add_resolves_aliases(client):
    h = login_with_consent(client)
    r = client.post("/profile/skills", headers=h, json={"skill": "postgres"})
    assert r.status_code == 201
    assert r.json()["skill"] == "PostgreSQL" and r.json()["status"] == "confirmed"
    assert r.json()["source"] == "manual"


def test_manual_add_unknown_skill_rejected(client):
    h = login_with_consent(client)
    assert client.post("/profile/skills", headers=h, json={"skill": "Underwater Basket Weaving"}).status_code == 422


def test_manual_add_reconfirms_a_rejected_skill(client):
    h = login_with_consent(client)
    analyze(client, h, add_resume(client, h, CV1))
    sid = skill_map(client, h)["Python"]["id"]
    client.patch(f"/profile/skills/{sid}", headers=h, json={"status": "rejected"})
    client.post("/profile/skills", headers=h, json={"skill": "Python"})
    assert skill_map(client, h)["Python"]["status"] == "confirmed"


def test_status_filter_and_validation(client):
    h = login_with_consent(client)
    analyze(client, h, add_resume(client, h, CV1))
    sid = skill_map(client, h)["SQL"]["id"]
    client.patch(f"/profile/skills/{sid}", headers=h, json={"status": "confirmed"})
    confirmed = client.get("/profile/skills?status=confirmed", headers=h).json()
    assert [s["skill"] for s in confirmed] == ["SQL"]
    assert client.get("/profile/skills?status=bogus", headers=h).status_code == 422
    assert client.patch(f"/profile/skills/{sid}", headers=h, json={"status": "verified"}).status_code == 422


def test_profile_skills_are_private(client):
    ha = login_with_consent(client, "token-alice-0001")
    hb = login_with_consent(client, "token-bob-000001")
    analyze(client, ha, add_resume(client, ha, CV1))
    sid = skill_map(client, ha)["Python"]["id"]
    assert client.get("/profile/skills", headers=hb).json() == []
    assert client.patch(f"/profile/skills/{sid}", headers=hb, json={"status": "rejected"}).status_code == 404
    assert skill_map(client, ha)["Python"]["status"] == "suggested"


def test_search_endpoint(client):
    h = login(client)
    r = client.get("/skills/search?q=pyth", headers=h)
    assert r.status_code == 200 and r.json()[0]["name"] == "Python"
    assert client.get("/skills/search?q=zzzzzz", headers=h).json() == []
    assert client.get("/skills/search?q=py").status_code == 401


def test_delete_account_removes_profile_skills(client):
    ha = login_with_consent(client, "token-alice-0001")
    hb = login_with_consent(client, "token-bob-000001")
    analyze(client, ha, add_resume(client, ha, CV1))
    analyze(client, hb, add_resume(client, hb, CV1))
    assert client.delete("/account", headers=ha).status_code == 204
    assert len(skill_map(client, hb)) >= 4  # Bob untouched


def test_deleting_a_resume_keeps_the_profile_skills(client):
    h = login_with_consent(client)
    rid = add_resume(client, h, CV1)
    analyze(client, h, rid)
    n = len(skill_map(client, h))
    client.delete(f"/resumes/{rid}", headers=h)
    assert len(skill_map(client, h)) == n  # profile is user-level (documented decision)
