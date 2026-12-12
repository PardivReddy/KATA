import os
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.main import app


def _register_and_login(client, email, password):
    registration = client.post(
        "/api/auth/register",
        json={"name": "Role Tester", "email": email, "password": password},
    )
    assert registration.status_code == 201
    login = client.post(
        "/api/auth/login", json={"email": email, "password": password}
    )
    assert login.status_code == 200
    return registration.json(), login.json()["access_token"]


def test_current_user_endpoint_returns_regular_user_role(monkeypatch):
    engine = create_engine(os.environ["DATABASE_URL"])
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    email = f"role-user-{uuid4().hex}@example.com"

    try:
        _, token = _register_and_login(TestClient(app), email, "RoleTester123!")
        response = TestClient(app).get(
            "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        assert response.json() == {"role": "user"}
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM users WHERE email = :email"), {"email": email}
            )
        engine.dispose()


def test_current_user_endpoint_returns_admin_role_after_promotion(monkeypatch):
    engine = create_engine(os.environ["DATABASE_URL"])
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    email = f"role-admin-{uuid4().hex}@example.com"

    try:
        _, token = _register_and_login(TestClient(app), email, "RoleTester123!")
        with engine.begin() as connection:
            connection.execute(
                text("UPDATE users SET role = 'admin' WHERE email = :email"),
                {"email": email},
            )

        response = TestClient(app).get(
            "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        assert response.json() == {"role": "admin"}
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM users WHERE email = :email"), {"email": email}
            )
        engine.dispose()


def test_current_user_endpoint_rejects_token_for_deleted_user(monkeypatch):
    engine = create_engine(os.environ["DATABASE_URL"])
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    email = f"deleted-role-user-{uuid4().hex}@example.com"

    try:
        registration, token = _register_and_login(
            TestClient(app), email, "RoleTester123!"
        )
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM users WHERE email = :email"), {"email": email}
            )

        response = TestClient(app).get(
            "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
        )

        assert registration["id"]
        assert response.status_code == 401
        assert response.json()["detail"] == "User no longer exists"
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM users WHERE email = :email"), {"email": email}
            )
        engine.dispose()


def test_current_user_endpoint_rejects_invalid_token(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")

    response = TestClient(app).get(
        "/api/auth/me", headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"


def test_current_user_endpoint_rejects_token_without_subject(monkeypatch):
    secret = "test-jwt-secret-for-event-ticket-kata"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)
    token = jwt.encode({}, secret, algorithm="HS256")

    response = TestClient(app).get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired token"
