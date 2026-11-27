from collections.abc import Callable, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """A test client backed by a fresh in-memory SQLite database."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def make_user(client: TestClient) -> Callable[..., dict[str, str]]:
    """Register a user, log in, and return auth headers."""

    def _make(email: str = "ada@example.com", password: str = "supersecret1") -> dict[str, str]:
        resp = client.post(
            "/api/v1/auth/register",
            json={"email": email, "full_name": "Ada Lovelace", "password": password},
        )
        assert resp.status_code == 201, resp.text
        resp = client.post("/api/v1/auth/login", data={"username": email, "password": password})
        assert resp.status_code == 200, resp.text
        return {"Authorization": f"Bearer {resp.json()['access_token']}"}

    return _make


@pytest.fixture
def auth_headers(make_user) -> dict[str, str]:
    return make_user()


@pytest.fixture
def project_id(client: TestClient, auth_headers: dict[str, str]) -> int:
    resp = client.post("/api/v1/projects", json={"name": "Website relaunch"}, headers=auth_headers)
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]
