from app.core.security import create_access_token


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_register_returns_user_without_password(client):
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": "Grace@Example.com", "full_name": "Grace Hopper", "password": "compiler123"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == "grace@example.com"
    assert "password" not in body and "hashed_password" not in body


def test_register_duplicate_email_conflicts(client, make_user):
    make_user("dup@example.com")
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": "dup@example.com", "full_name": "Someone", "password": "anotherpass"},
    )
    assert resp.status_code == 409


def test_register_rejects_short_password(client):
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": "x@example.com", "full_name": "X", "password": "short"},
    )
    assert resp.status_code == 422


def test_login_with_wrong_password_fails(client, make_user):
    make_user("ada@example.com", "supersecret1")
    resp = client.post("/api/v1/auth/login", data={"username": "ada@example.com", "password": "wrongpass1"})
    assert resp.status_code == 401


def test_me_requires_auth(client):
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_returns_current_user(client, auth_headers):
    resp = client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "ada@example.com"


def test_invalid_and_expired_tokens_are_rejected(client, make_user):
    make_user()
    bad = {"Authorization": "Bearer not-a-real-token"}
    assert client.get("/api/v1/auth/me", headers=bad).status_code == 401

    expired = create_access_token("1", expires_minutes=-1)
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert resp.status_code == 401
