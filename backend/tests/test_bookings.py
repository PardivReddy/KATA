import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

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


def test_user_can_list_only_their_own_bookings(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")

    suffix = uuid4().hex
    own_event_id = uuid4()
    other_event_id = uuid4()
    own_event_code = f"MINE-{suffix}"
    other_event_code = f"OTHER-{suffix}"
    own_email = f"my-bookings-{suffix}@example.com"
    other_email = f"other-bookings-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    own_registration = client.post(
        "/api/auth/register",
        json={"name": "Booking Owner", "email": own_email, "password": password},
    )
    other_registration = client.post(
        "/api/auth/register",
        json={"name": "Another User", "email": other_email, "password": password},
    )
    assert own_registration.status_code == 201
    assert other_registration.status_code == 201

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
                CREATE TABLE IF NOT EXISTS bookings (
                    id UUID PRIMARY KEY,
                    user_id UUID NOT NULL REFERENCES users(id),
                    event_id UUID NOT NULL REFERENCES events(id),
                    tickets INTEGER NOT NULL,
                    total_price NUMERIC(10, 2) NOT NULL,
                    booked_at TIMESTAMPTZ NOT NULL,
                    status VARCHAR(20) NOT NULL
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
                ) VALUES
                    (:own_event_id, :own_event_code, 'My Concert', 'Main Hall',
                     'concert', CURRENT_TIMESTAMP + INTERVAL '3 days', 35.00, 8),
                    (:other_event_id, :other_event_code, 'Other Concert', 'Main Hall',
                     'concert', CURRENT_TIMESTAMP + INTERVAL '4 days', 50.00, 8)
                """
            ),
            {
                "own_event_id": own_event_id,
                "own_event_code": own_event_code,
                "other_event_id": other_event_id,
                "other_event_code": other_event_code,
            },
        )
        connection.execute(
            text(
                """
                INSERT INTO bookings (
                    id, user_id, event_id, tickets, total_price, booked_at, status
                ) VALUES
                    (:own_booking_id, :own_user_id, :own_event_id, 2, 70.00,
                     CURRENT_TIMESTAMP, 'confirmed'),
                    (:other_booking_id, :other_user_id, :other_event_id, 1, 50.00,
                     CURRENT_TIMESTAMP, 'confirmed')
                """
            ),
            {
                "own_booking_id": uuid4(),
                "own_user_id": own_registration.json()["id"],
                "own_event_id": own_event_id,
                "other_booking_id": uuid4(),
                "other_user_id": other_registration.json()["id"],
                "other_event_id": other_event_id,
            },
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": own_email, "password": password},
        )
        assert login.status_code == 200

        response = client.get(
            "/api/bookings/me",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 200
        bookings = response.json()
        assert len(bookings) == 1
        assert bookings[0]["event_id"] == str(own_event_id)
        assert bookings[0]["tickets"] == 2
        assert bookings[0]["status"] == "confirmed"
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM bookings WHERE event_id IN (:own, :other)"),
                {"own": own_event_id, "other": other_event_id},
            )
            connection.execute(
                text("DELETE FROM events WHERE id IN (:own, :other)"),
                {"own": own_event_id, "other": other_event_id},
            )
            connection.execute(
                text("DELETE FROM users WHERE email IN (:own, :other)"),
                {"own": own_email, "other": other_email},
            )
        engine.dispose()


def test_cancelling_booking_restores_seats_before_event_starts(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")

    suffix = uuid4().hex
    event_id = uuid4()
    booking_id = uuid4()
    event_code = f"CANCEL-{suffix}"
    email = f"cancel-booking-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Cancellation Tester", "email": email, "password": password},
    )
    assert registration.status_code == 201
    user_id = registration.json()["id"]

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
                CREATE TABLE IF NOT EXISTS bookings (
                    id UUID PRIMARY KEY,
                    user_id UUID NOT NULL REFERENCES users(id),
                    event_id UUID NOT NULL REFERENCES events(id),
                    tickets INTEGER NOT NULL,
                    total_price NUMERIC(10, 2) NOT NULL,
                    booked_at TIMESTAMPTZ NOT NULL,
                    status VARCHAR(20) NOT NULL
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
                    :event_id, :event_code, 'Cancellation Concert', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '3 days', 35.00, 8
                )
                """
            ),
            {"event_id": event_id, "event_code": event_code},
        )
        connection.execute(
            text(
                """
                INSERT INTO bookings (
                    id, user_id, event_id, tickets, total_price, booked_at, status
                ) VALUES (
                    :booking_id, :user_id, :event_id, 2, 70.00,
                    CURRENT_TIMESTAMP, 'confirmed'
                )
                """
            ),
            {"booking_id": booking_id, "user_id": user_id, "event_id": event_id},
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 200
        with engine.connect() as connection:
            booking_status = connection.execute(
                text("SELECT status FROM bookings WHERE id = :booking_id"),
                {"booking_id": booking_id},
            ).scalar_one()
            seats_available = connection.execute(
                text("SELECT seats_available FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()

        assert booking_status == "cancelled"
        assert seats_available == 10
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM bookings WHERE id = :booking_id"),
                {"booking_id": booking_id},
            )
            connection.execute(
                text("DELETE FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            )
            connection.execute(
                text("DELETE FROM users WHERE id = :user_id"),
                {"user_id": user_id},
            )
        engine.dispose()


def test_booking_more_tickets_than_available_does_not_change_seats(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")

    suffix = uuid4().hex
    event_id = uuid4()
    event_code = f"SOLD-OUT-{suffix}"
    email = f"sold-out-booking-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Sold Out Tester", "email": email, "password": password},
    )
    assert registration.status_code == 201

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
                    :event_id, :event_code, 'Nearly Sold Out', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '3 days', 35.00, 1
                )
                """
            ),
            {"event_id": event_id, "event_code": event_code},
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.post(
            f"/api/events/{event_id}/book",
            json={"tickets": 2},
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 409
        with engine.connect() as connection:
            seats_available = connection.execute(
                text("SELECT seats_available FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()
            booking_count = connection.execute(
                text("SELECT COUNT(*) FROM bookings WHERE event_id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()

        assert seats_available == 1
        assert booking_count == 0
    finally:
        with engine.begin() as connection:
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


def test_user_cannot_cancel_another_users_booking(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")

    suffix = uuid4().hex
    event_id = uuid4()
    booking_id = uuid4()
    event_code = f"OWNERSHIP-{suffix}"
    owner_email = f"booking-owner-{suffix}@example.com"
    other_email = f"booking-other-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    owner_registration = client.post(
        "/api/auth/register",
        json={"name": "Booking Owner", "email": owner_email, "password": password},
    )
    other_registration = client.post(
        "/api/auth/register",
        json={"name": "Other User", "email": other_email, "password": password},
    )
    assert owner_registration.status_code == 201
    assert other_registration.status_code == 201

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
                CREATE TABLE IF NOT EXISTS bookings (
                    id UUID PRIMARY KEY,
                    user_id UUID NOT NULL REFERENCES users(id),
                    event_id UUID NOT NULL REFERENCES events(id),
                    tickets INTEGER NOT NULL,
                    total_price NUMERIC(10, 2) NOT NULL,
                    booked_at TIMESTAMPTZ NOT NULL,
                    status VARCHAR(20) NOT NULL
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
                    :event_id, :event_code, 'Private Booking Concert', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '3 days', 35.00, 8
                )
                """
            ),
            {"event_id": event_id, "event_code": event_code},
        )
        connection.execute(
            text(
                """
                INSERT INTO bookings (
                    id, user_id, event_id, tickets, total_price, booked_at, status
                ) VALUES (
                    :booking_id, :user_id, :event_id, 2, 70.00,
                    CURRENT_TIMESTAMP, 'confirmed'
                )
                """
            ),
            {
                "booking_id": booking_id,
                "user_id": owner_registration.json()["id"],
                "event_id": event_id,
            },
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": other_email, "password": password},
        )
        assert login.status_code == 200

        response = client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 409
        with engine.connect() as connection:
            booking_status = connection.execute(
                text("SELECT status FROM bookings WHERE id = :booking_id"),
                {"booking_id": booking_id},
            ).scalar_one()
            seats_available = connection.execute(
                text("SELECT seats_available FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()

        assert booking_status == "confirmed"
        assert seats_available == 8
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM bookings WHERE id = :booking_id"),
                {"booking_id": booking_id},
            )
            connection.execute(
                text("DELETE FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            )
            connection.execute(
                text("DELETE FROM users WHERE email IN (:owner, :other)"),
                {"owner": owner_email, "other": other_email},
            )
        engine.dispose()


def test_booking_cannot_be_cancelled_twice(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")

    suffix = uuid4().hex
    event_id = uuid4()
    booking_id = uuid4()
    event_code = f"ONCE-{suffix}"
    email = f"single-cancel-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Single Cancel Tester", "email": email, "password": password},
    )
    assert registration.status_code == 201
    user_id = registration.json()["id"]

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
                CREATE TABLE IF NOT EXISTS bookings (
                    id UUID PRIMARY KEY,
                    user_id UUID NOT NULL REFERENCES users(id),
                    event_id UUID NOT NULL REFERENCES events(id),
                    tickets INTEGER NOT NULL,
                    total_price NUMERIC(10, 2) NOT NULL,
                    booked_at TIMESTAMPTZ NOT NULL,
                    status VARCHAR(20) NOT NULL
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
                    :event_id, :event_code, 'Single Cancel Concert', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '3 days', 35.00, 8
                )
                """
            ),
            {"event_id": event_id, "event_code": event_code},
        )
        connection.execute(
            text(
                """
                INSERT INTO bookings (
                    id, user_id, event_id, tickets, total_price, booked_at, status
                ) VALUES (
                    :booking_id, :user_id, :event_id, 2, 70.00,
                    CURRENT_TIMESTAMP, 'confirmed'
                )
                """
            ),
            {"booking_id": booking_id, "user_id": user_id, "event_id": event_id},
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        cancel_url = f"/api/bookings/{booking_id}/cancel"

        first_response = client.post(cancel_url, headers=headers)
        second_response = client.post(cancel_url, headers=headers)

        assert first_response.status_code == 200
        assert second_response.status_code == 409
        with engine.connect() as connection:
            booking_status = connection.execute(
                text("SELECT status FROM bookings WHERE id = :booking_id"),
                {"booking_id": booking_id},
            ).scalar_one()
            seats_available = connection.execute(
                text("SELECT seats_available FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()

        assert booking_status == "cancelled"
        assert seats_available == 10
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM bookings WHERE id = :booking_id"),
                {"booking_id": booking_id},
            )
            connection.execute(
                text("DELETE FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            )
            connection.execute(
                text("DELETE FROM users WHERE id = :user_id"),
                {"user_id": user_id},
            )
        engine.dispose()


def test_booking_cannot_be_cancelled_after_event_starts(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")

    suffix = uuid4().hex
    event_id = uuid4()
    booking_id = uuid4()
    event_code = f"STARTED-{suffix}"
    email = f"started-event-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Started Event Tester", "email": email, "password": password},
    )
    assert registration.status_code == 201
    user_id = registration.json()["id"]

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
                CREATE TABLE IF NOT EXISTS bookings (
                    id UUID PRIMARY KEY,
                    user_id UUID NOT NULL REFERENCES users(id),
                    event_id UUID NOT NULL REFERENCES events(id),
                    tickets INTEGER NOT NULL,
                    total_price NUMERIC(10, 2) NOT NULL,
                    booked_at TIMESTAMPTZ NOT NULL,
                    status VARCHAR(20) NOT NULL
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
                    :event_id, :event_code, 'Started Concert', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP - INTERVAL '1 minute', 35.00, 8
                )
                """
            ),
            {"event_id": event_id, "event_code": event_code},
        )
        connection.execute(
            text(
                """
                INSERT INTO bookings (
                    id, user_id, event_id, tickets, total_price, booked_at, status
                ) VALUES (
                    :booking_id, :user_id, :event_id, 2, 70.00,
                    CURRENT_TIMESTAMP, 'confirmed'
                )
                """
            ),
            {"booking_id": booking_id, "user_id": user_id, "event_id": event_id},
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.post(
            f"/api/bookings/{booking_id}/cancel",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 409
        with engine.connect() as connection:
            booking_status = connection.execute(
                text("SELECT status FROM bookings WHERE id = :booking_id"),
                {"booking_id": booking_id},
            ).scalar_one()
            seats_available = connection.execute(
                text("SELECT seats_available FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()

        assert booking_status == "confirmed"
        assert seats_available == 8
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM bookings WHERE id = :booking_id"),
                {"booking_id": booking_id},
            )
            connection.execute(
                text("DELETE FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            )
            connection.execute(
                text("DELETE FROM users WHERE id = :user_id"),
                {"user_id": user_id},
            )
        engine.dispose()


def test_past_event_cannot_be_booked_and_seats_remain_unchanged(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")

    suffix = uuid4().hex
    event_id = uuid4()
    event_code = f"PAST-BOOKING-{suffix}"
    email = f"past-event-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Past Event Tester", "email": email, "password": password},
    )
    assert registration.status_code == 201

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
                    :event_id, :event_code, 'Past Concert', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP - INTERVAL '1 day', 35.00, 8
                )
                """
            ),
            {"event_id": event_id, "event_code": event_code},
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.post(
            f"/api/events/{event_id}/book",
            json={"tickets": 1},
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 409
        with engine.connect() as connection:
            seats_available = connection.execute(
                text("SELECT seats_available FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()
            booking_count = connection.execute(
                text("SELECT COUNT(*) FROM bookings WHERE event_id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()

        assert seats_available == 8
        assert booking_count == 0
    finally:
        with engine.begin() as connection:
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


def test_booking_rejects_zero_tickets_without_changing_seats(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")

    suffix = uuid4().hex
    event_id = uuid4()
    event_code = f"ZERO-{suffix}"
    email = f"zero-ticket-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Zero Ticket Tester", "email": email, "password": password},
    )
    assert registration.status_code == 201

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
                    :event_id, :event_code, 'Zero Ticket Concert', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '3 days', 35.00, 10
                )
                """
            ),
            {"event_id": event_id, "event_code": event_code},
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.post(
            f"/api/events/{event_id}/book",
            json={"tickets": 0},
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 422
        with engine.connect() as connection:
            seats_available = connection.execute(
                text("SELECT seats_available FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()

        assert seats_available == 10
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            )
            connection.execute(
                text("DELETE FROM users WHERE email = :email"),
                {"email": email},
            )
        engine.dispose()


def test_booking_rejects_fractional_tickets_without_changing_seats(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")

    suffix = uuid4().hex
    event_id = uuid4()
    event_code = f"FRACTION-{suffix}"
    email = f"fractional-ticket-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Fractional Ticket Tester", "email": email, "password": password},
    )
    assert registration.status_code == 201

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
                    :event_id, :event_code, 'Fractional Ticket Concert', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '3 days', 35.00, 10
                )
                """
            ),
            {"event_id": event_id, "event_code": event_code},
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.post(
            f"/api/events/{event_id}/book",
            json={"tickets": 1.5},
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 422
        with engine.connect() as connection:
            seats_available = connection.execute(
                text("SELECT seats_available FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()

        assert seats_available == 10
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            )
            connection.execute(
                text("DELETE FROM users WHERE email = :email"),
                {"email": email},
            )
        engine.dispose()


def test_new_user_can_list_bookings_before_any_booking_exists(monkeypatch):
    database_url = make_url(os.environ["DATABASE_URL"])
    admin_engine = create_engine(database_url)
    schema_name = f"empty_bookings_{uuid4().hex}"
    scoped_database_url = database_url.set(
        query={
            **database_url.query,
            "options": f"-c search_path={schema_name}",
        }
    )
    monkeypatch.setenv("DATABASE_URL", scoped_database_url.render_as_string(hide_password=False))
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    scoped_engine = create_engine(scoped_database_url)
    email = f"empty-bookings-{uuid4().hex}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    with admin_engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema_name}"'))

    try:
        registration = client.post(
            "/api/auth/register",
            json={"name": "New Booking User", "email": email, "password": password},
        )
        assert registration.status_code == 201
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.get(
            "/api/bookings/me",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 200
        assert response.json() == []
    finally:
        scoped_engine.dispose()
        with admin_engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema_name}" CASCADE'))
        admin_engine.dispose()
