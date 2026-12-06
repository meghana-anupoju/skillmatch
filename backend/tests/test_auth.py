from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings
from app.core.security import create_access_token, decode_access_token
from tests.conftest import login


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_login_creates_user_and_returns_token(client):
    r = client.post("/auth/google", json={"id_token": "token-alice-0001"})
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "alice@example.com"


def test_login_twice_does_not_duplicate_user(client):
    a = client.post("/auth/google", json={"id_token": "token-alice-0001"}).json()["user"]["id"]
    b = client.post("/auth/google", json={"id_token": "token-alice-0001"}).json()["user"]["id"]
    assert a == b


def test_invalid_google_token_is_rejected(client):
    r = client.post("/auth/google", json={"id_token": "not-a-real-token-xyz"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid Google token"


def test_me_requires_auth(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_me_returns_current_user(client):
    h = login(client)
    assert client.get("/auth/me", headers=h).json()["email"] == "alice@example.com"


def test_expired_token_is_rejected(client):
    s = get_settings()
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        s.jwt_secret, algorithm=s.jwt_algorithm)
    assert decode_access_token(expired) is None
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


def test_token_signed_with_wrong_secret_is_rejected():
    forged = jwt.encode({"sub": "1"}, "x" * 40, algorithm="HS256")
    assert decode_access_token(forged) is None
    assert decode_access_token(create_access_token(5)) == 5


def test_update_profile_and_consent(client):
    h = login(client)
    r = client.patch("/auth/me", headers=h,
                     json={"target_role": "Data Analyst", "college_year": 4, "consent": True})
    assert r.status_code == 200
    body = r.json()
    assert body["target_role"] == "Data Analyst" and body["college_year"] == 4
    assert body["consent_at"] is not None


def test_profile_validation(client):
    h = login(client)
    assert client.patch("/auth/me", headers=h, json={"college_year": 99}).status_code == 422


def test_delete_account_removes_user(client):
    h = login(client)
    assert client.delete("/account", headers=h).status_code == 204
    assert client.get("/auth/me", headers=h).status_code == 401


def test_users_are_isolated(client):
    ha, hb = login(client, "token-alice-0001"), login(client, "token-bob-000001")
    client.patch("/auth/me", headers=ha, json={"target_role": "ML Engineer"})
    assert client.get("/auth/me", headers=hb).json()["target_role"] is None
