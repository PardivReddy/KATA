import os
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from google.auth.exceptions import GoogleAuthError
from sqlalchemy import create_engine, text

from app.main import app


def _remove_user(engine, email):
    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM users WHERE email = :email"), {"email": email}
        )


def _stub_google_verification(monkeypatch, claims):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id")
    verified = {}

    def verify(credential, request, audience):
        verified["credential"] = credential
        verified["audience"] = audience
        return claims

    monkeypatch.setattr(
        "app.services.auth_service.google_id_token.verify_oauth2_token", verify
    )
    return verified


def test_google_sign_in_verifies_credential_and_creates_user(monkeypatch):
    engine = create_engine(os.environ["DATABASE_URL"])
    secret = "test-jwt-secret-for-event-ticket-kata"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)
    email = f"google-user-{uuid4().hex}@example.com"
    credential = "a-verified-google-credential"
    verified = _stub_google_verification(
        monkeypatch,
        {"email": email, "email_verified": True, "name": "Google Tester"},
    )

    try:
        response = TestClient(app).post(
            "/api/auth/google", json={"credential": credential}
        )

        assert response.status_code == 200
        session = response.json()
        assert set(session) == {"access_token", "token_type", "name", "email"}
        assert session["token_type"] == "bearer"
        assert session["name"] == "Google Tester"
        assert session["email"] == email
        assert verified == {
            "credential": credential,
            "audience": "test-google-client-id",
        }

        claims = jwt.decode(session["access_token"], secret, algorithms=["HS256"])
        with engine.connect() as connection:
            user = connection.execute(
                text(
                    "SELECT id, name, email, role FROM users WHERE email = :email"
                ),
                {"email": email},
            ).mappings().one()

        assert claims["sub"] == str(user["id"])
        assert user["name"] == "Google Tester"
        assert user["role"] == "user"
    finally:
        _remove_user(engine, email)
        engine.dispose()


def test_google_sign_in_reuses_account_with_same_verified_email(monkeypatch):
    engine = create_engine(os.environ["DATABASE_URL"])
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    email = f"google-linked-user-{uuid4().hex}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app)
    registration = client.post(
        "/api/auth/register",
        json={"name": "Existing Account", "email": email, "password": password},
    )
    assert registration.status_code == 201
    verified = _stub_google_verification(
        monkeypatch,
        {"email": email, "email_verified": True, "name": "Google Profile"},
    )

    try:
        response = client.post(
            "/api/auth/google", json={"credential": "verified-existing-user"}
        )

        assert response.status_code == 200
        assert response.json()["name"] == "Existing Account"
        assert response.json()["email"] == email
        assert verified["audience"] == "test-google-client-id"

        with engine.connect() as connection:
            rows = connection.execute(
                text("SELECT id, name FROM users WHERE email = :email"),
                {"email": email},
            ).mappings().all()
        assert len(rows) == 1
        assert str(rows[0]["id"]) == registration.json()["id"]
    finally:
        _remove_user(engine, email)
        engine.dispose()


def test_google_sign_in_uses_email_prefix_when_name_is_missing(monkeypatch):
    engine = create_engine(os.environ["DATABASE_URL"])
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    email = f"fallback-name-{uuid4().hex}@example.com"
    _stub_google_verification(
        monkeypatch, {"email": email, "email_verified": True}
    )

    try:
        response = TestClient(app).post(
            "/api/auth/google", json={"credential": "verified-no-name"}
        )
        assert response.status_code == 200
        assert response.json()["name"] == email.partition("@")[0]
    finally:
        _remove_user(engine, email)
        engine.dispose()


def test_google_sign_in_requires_server_configuration(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)

    response = TestClient(app).post(
        "/api/auth/google", json={"credential": "some-credential"}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Google sign-in is not configured"


@pytest.mark.parametrize(
    "error",
    [ValueError("bad token"), GoogleAuthError("verification failed")],
)
def test_google_sign_in_rejects_provider_verification_errors(monkeypatch, error):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id")

    def reject_credential(*args):
        raise error

    monkeypatch.setattr(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        reject_credential,
    )

    response = TestClient(app).post(
        "/api/auth/google", json={"credential": "invalid-credential"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == (
        "Google credential is invalid or its email is not verified"
    )


@pytest.mark.parametrize(
    "claims",
    [
        {"email": "unverified@example.com", "email_verified": False},
        {"email_verified": True},
    ],
)
def test_google_sign_in_rejects_unverified_or_missing_email(monkeypatch, claims):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    _stub_google_verification(monkeypatch, claims)

    response = TestClient(app).post(
        "/api/auth/google", json={"credential": "verified-by-provider"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == (
        "Google credential is invalid or its email is not verified"
    )
