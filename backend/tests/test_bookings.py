import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.main import app


def test_booking_creates_record_and_decreases_available_seats(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")

    suffix = uuid4().hex
    event_id = uuid4()
    event_code = f"BOOK-{suffix}"
    email = f"booking-tester-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id UUID PRIMARY KEY,
                    event_code VARCHAR(50) NOT NULL UNIQUE,
                    name VARCHAR(255) NOT NULL,
                    venue VARCHAR(255) NOT NULL,
                    category VARCHAR(50) NOT NULL,
                    date_time TIMESTAMPTZ NOT NULL,
                    ticket_price NUMERIC(10, 2) NOT NULL,
                    seats_available INTEGER NOT NULL
                )
                """
            )
        )
        connection.execute(
            text(
                """
                INSERT INTO events (
                    id, event_code, name, venue, category, date_time,
                    ticket_price, seats_available
                ) VALUES (
                    :id, :event_code, 'Booking Concert', 'Main Hall',
                    'concert', :date_time, 35.00, 10
                )
                """
            ),
            {
                "id": event_id,
                "event_code": event_code,
                "date_time": datetime.now(timezone.utc) + timedelta(days=3),
            },
        )

    try:
        registration = client.post(
            "/api/auth/register",
            json={"name": "Booking Tester", "email": email, "password": password},
        )
        assert registration.status_code == 201
        user_id = registration.json()["id"]

        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        response = client.post(
            f"/api/events/{event_id}/book",
            json={"tickets": 2},
            headers=headers,
        )

        assert response.status_code == 201
        with engine.connect() as connection:
            seats_available = connection.execute(
                text("SELECT seats_available FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()
            booking = connection.execute(
                text(
                    """
                    SELECT tickets, total_price, status
                    FROM bookings
                    WHERE user_id = :user_id AND event_id = :event_id
                    """
                ),
                {"user_id": user_id, "event_id": event_id},
            ).mappings().one()

        assert seats_available == 8
        assert booking["tickets"] == 2
        assert booking["total_price"] == Decimal("70.00")
        assert booking["status"] == "confirmed"
    finally:
        with engine.begin() as connection:
            has_bookings_table = connection.execute(
                text("SELECT to_regclass('public.bookings') IS NOT NULL")
            ).scalar_one()
            if has_bookings_table:
                connection.execute(
                    text("DELETE FROM bookings WHERE event_id = :event_id"),
                    {"event_id": event_id},
                )
            connection.execute(
                text("DELETE FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            )
            connection.execute(
                text("DELETE FROM users WHERE email = :email"),
                {"email": email},
            )
        engine.dispose()
