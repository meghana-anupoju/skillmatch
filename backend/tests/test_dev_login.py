import pytest
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from tests.conftest import login_with_consent


def test_dev_login_does_not_exist_by_default(client):
    r = client.post("/auth/dev-login", json={"email": "a@b.co"})
    assert r.status_code == 404


def test_dev_login_works_only_when_enabled_in_development(client, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "dev_login_enabled", True)
    r = client.post("/auth/dev-login", json={"email": "Dev@Example.com", "name": "Dev"})
    assert r.status_code == 200 and r.json()["user"]["email"] == "dev@example.com"
    token = r.json()["access_token"]
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    again = client.post("/auth/dev-login", json={"email": "dev@example.com"}).json()
    assert again["user"]["id"] == r.json()["user"]["id"]          # same person, no duplicate user
    monkeypatch.setattr(s, "environment", "production")           # flag on but not development
    assert client.post("/auth/dev-login", json={"email": "dev@example.com"}).status_code == 404


def test_dev_login_validates_the_email(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "dev_login_enabled", True)
    assert client.post("/auth/dev-login", json={"email": "not-an-email"}).status_code == 422


def test_the_app_refuses_to_start_with_dev_login_outside_development():
    base = dict(jwt_secret="x" * 40)
    with pytest.raises(ValidationError):
        Settings(environment="production", dev_login_enabled=True, **base)
    assert Settings(environment="development", dev_login_enabled=True, **base).dev_login_enabled
    assert Settings(environment="production", **base).dev_login_enabled is False


def test_dev_users_cannot_collide_with_google_users(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "dev_login_enabled", True)
    h = login_with_consent(client, "token-alice-0001")                  # a real (fake-verified) google user
    me = client.get("/auth/me", headers=h).json()
    dev = client.post("/auth/dev-login", json={"email": me["email"]}).json()
    assert dev["user"]["id"] != me["id"]
