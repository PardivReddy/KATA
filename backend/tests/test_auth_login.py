import os
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient

from app.main import app


def test_login_returns_signed_bearer_token_for_registered_user(monkeypatch):
    secret = "test-jwt-secret-for-event-ticket-kata"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)
    email = f"login-tester-{uuid4()}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Login Tester", "email": email, "password": password},
    )
    assert registration.status_code == 201

    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )

    assert response.status_code == 200
    token_response = response.json()
    assert set(token_response) == {"access_token", "token_type"}
    assert token_response["token_type"] == "bearer"

    claims = jwt.decode(
        token_response["access_token"], secret, algorithms=["HS256"]
    )
    assert claims["sub"] == registration.json()["id"]
