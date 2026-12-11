import os
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.main import app


def test_register_creates_user_and_returns_safe_profile():
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    name = "Ticket Tester"
    email = f"ticket-tester-{uuid4()}@example.com"
    password = "StrongTestPassword123!"

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    response = TestClient(app).post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password},
    )

    assert response.status_code == 201
    profile = response.json()
    assert set(profile) == {"id", "name", "email"}
    assert profile["name"] == name
    assert profile["email"] == email
    assert password not in response.text

    with engine.connect() as connection:
        created_user = connection.execute(
            text("SELECT id, name, email FROM users WHERE email = :email"),
            {"email": email},
        ).mappings().one_or_none()

    assert created_user is not None
    assert str(created_user["id"]) == str(profile["id"])
    assert created_user["name"] == name
