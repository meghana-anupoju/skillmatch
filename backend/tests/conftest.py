import os

# Settings are read from the environment, so set test values before importing the app.
os.environ["JWT_SECRET"] = "test-secret-test-secret-test-secret-123"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["GOOGLE_CLIENT_ID"] = "test-client-id"
import tempfile  # noqa: E402

UPLOAD_ROOT = tempfile.mkdtemp(prefix="skillmatch-test-uploads-")
os.environ["UPLOAD_DIR"] = UPLOAD_ROOT
os.environ["VERIFICATION_ALLOW_UNREVIEWED"] = "true"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.models  # noqa: E402,F401
from app.api.deps import get_google_verifier  # noqa: E402
from app.db import Base, get_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services.google_verifier import GoogleIdentity, GoogleTokenError  # noqa: E402

FAKE_USERS = {
    "token-alice-0001": GoogleIdentity(sub="sub-alice", email="alice@example.com", name="Alice"),
    "token-bob-000001": GoogleIdentity(sub="sub-bob", email="bob@example.com", name="Bob"),
}


def fake_verifier(token: str) -> GoogleIdentity:
    if token not in FAKE_USERS:
        raise GoogleTokenError("bad token")
    return FAKE_USERS[token]


@pytest.fixture(autouse=True)
def clean_uploads():
    import shutil
    yield
    for child in os.listdir(UPLOAD_ROOT):
        shutil.rmtree(os.path.join(UPLOAD_ROOT, child), ignore_errors=True)


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.state.Session = Session  # lets tests inspect the database directly
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_google_verifier] = lambda: fake_verifier
    with TestClient(app) as c:
        yield c


def login(client, token="token-alice-0001") -> dict:
    r = client.post("/auth/google", json={"id_token": token})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def login_with_consent(client, token="token-alice-0001") -> dict:
    h = login(client, token)
    assert client.patch("/auth/me", headers=h, json={"consent": True}).status_code == 200
    return h


def pytest_addoption(parser):
    parser.addoption("--runslow", action="store_true", default=False,
                     help="also run slow tests (for example the one that executes every code question)")


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: slow test, skipped unless --runslow is given")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--runslow"):
        return
    skip = pytest.mark.skip(reason="slow test: run with --runslow (always do this after editing questions)")
    for item in items:
        if "slow" in item.keywords:
            item.add_marker(skip)
