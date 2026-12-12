import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.main import app


def test_regular_user_cannot_create_event(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    email = f"regular-event-user-{uuid4().hex}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Regular User", "email": email, "password": password},
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200

    response = client.post(
        "/api/events",
        json={
            "event_code": f"REGULAR-{uuid4().hex}",
            "name": "Unauthorized Event",
            "venue": "Main Hall",
            "category": "concert",
            "date_time": (datetime.now(timezone.utc) + timedelta(days=10)).isoformat(),
            "ticket_price": "40.00",
            "seats_available": 50,
        },
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )

    assert response.status_code == 403


def test_admin_can_create_event(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    suffix = uuid4().hex
    event_code = f"ADMIN-{suffix}"
    email = f"event-admin-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Event Admin", "email": email, "password": password},
    )
    assert registration.status_code == 201

    with engine.begin() as connection:
        connection.execute(
            text("UPDATE users SET role = 'admin' WHERE email = :email"),
            {"email": email},
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        event_date = datetime.now(timezone.utc) + timedelta(days=10)
        response = client.post(
            "/api/events",
            json={
                "event_code": event_code,
                "name": "Admin Created Concert",
                "venue": "Main Hall",
                "category": "concert",
                "date_time": event_date.isoformat(),
                "ticket_price": "42.50",
                "seats_available": 40,
            },
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 201
        created_event = response.json()
        assert created_event["event_code"] == event_code
        assert created_event["name"] == "Admin Created Concert"
        assert created_event["ticket_price"] == "42.50"
        assert created_event["seats_available"] == 40

        with engine.connect() as connection:
            saved_event = connection.execute(
                text(
                    """
                    SELECT name, venue, category, ticket_price, seats_available
                    FROM events
                    WHERE event_code = :event_code
                    """
                ),
                {"event_code": event_code},
            ).mappings().one()

        assert saved_event["name"] == "Admin Created Concert"
        assert saved_event["ticket_price"] == 42.50
        assert saved_event["seats_available"] == 40
    finally:
        with engine.begin() as connection:
            has_events_table = connection.execute(
                text("SELECT to_regclass('public.events') IS NOT NULL")
            ).scalar_one()
            if has_events_table:
                connection.execute(
                    text("DELETE FROM events WHERE event_code = :event_code"),
                    {"event_code": event_code},
                )
            connection.execute(
                text("DELETE FROM users WHERE email = :email"),
                {"email": email},
            )
        engine.dispose()


def test_admin_can_update_event_details(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    suffix = uuid4().hex
    event_id = uuid4()
    event_code = f"UPDATE-{suffix}"
    email = f"update-admin-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Update Admin", "email": email, "password": password},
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
            text("UPDATE users SET role = 'admin' WHERE email = :email"),
            {"email": email},
        )
        connection.execute(
            text(
                """
                INSERT INTO events (
                    id, event_code, name, venue, category, date_time,
                    ticket_price, seats_available
                ) VALUES (
                    :event_id, :event_code, 'Old Concert', 'Old Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '10 days', 25.00, 20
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

        new_date = datetime.now(timezone.utc) + timedelta(days=20)
        response = client.put(
            f"/api/events/{event_id}",
            json={
                "event_code": event_code,
                "name": "Updated Concert",
                "venue": "New Hall",
                "category": "music",
                "date_time": new_date.isoformat(),
                "ticket_price": "55.00",
                "seats_available": 35,
            },
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 200
        updated_event = response.json()
        assert updated_event["name"] == "Updated Concert"
        assert updated_event["venue"] == "New Hall"
        assert updated_event["category"] == "music"
        assert updated_event["ticket_price"] == "55.00"
        assert updated_event["seats_available"] == 35

        with engine.connect() as connection:
            saved_name = connection.execute(
                text("SELECT name FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()
        assert saved_name == "Updated Concert"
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


def test_admin_can_delete_event(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    suffix = uuid4().hex
    event_id = uuid4()
    event_code = f"DELETE-{suffix}"
    email = f"delete-admin-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Delete Admin", "email": email, "password": password},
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
            text("UPDATE users SET role = 'admin' WHERE email = :email"),
            {"email": email},
        )
        connection.execute(
            text(
                """
                INSERT INTO events (
                    id, event_code, name, venue, category, date_time,
                    ticket_price, seats_available
                ) VALUES (
                    :event_id, :event_code, 'Event to Delete', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '10 days', 25.00, 20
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

        response = client.delete(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 204
        with engine.connect() as connection:
            event_count = connection.execute(
                text("SELECT COUNT(*) FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()
        assert event_count == 0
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


def test_admin_can_add_seats_to_event(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    suffix = uuid4().hex
    event_id = uuid4()
    event_code = f"SEATS-{suffix}"
    email = f"seats-admin-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Seats Admin", "email": email, "password": password},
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
            text("UPDATE users SET role = 'admin' WHERE email = :email"),
            {"email": email},
        )
        connection.execute(
            text(
                """
                INSERT INTO events (
                    id, event_code, name, venue, category, date_time,
                    ticket_price, seats_available
                ) VALUES (
                    :event_id, :event_code, 'Seat Expansion Concert', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '10 days', 25.00, 20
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
            f"/api/events/{event_id}/add-seats",
            json={"seats": 50},
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 200
        assert response.json()["seats_available"] == 70
        with engine.connect() as connection:
            seats_available = connection.execute(
                text("SELECT seats_available FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()
        assert seats_available == 70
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


def test_admin_cannot_update_event_to_duplicate_event_code(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    suffix = uuid4().hex
    target_event_id = uuid4()
    existing_event_id = uuid4()
    target_code = f"TARGET-{suffix}"
    existing_code = f"EXISTING-{suffix}"
    email = f"unique-code-admin-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Unique Code Admin", "email": email, "password": password},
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
            text("UPDATE users SET role = 'admin' WHERE email = :email"),
            {"email": email},
        )
        connection.execute(
            text(
                """
                INSERT INTO events (
                    id, event_code, name, venue, category, date_time,
                    ticket_price, seats_available
                ) VALUES
                    (:target_id, :target_code, 'Target Event', 'First Hall',
                     'concert', CURRENT_TIMESTAMP + INTERVAL '10 days', 25.00, 20),
                    (:existing_id, :existing_code, 'Existing Event', 'Second Hall',
                     'conference', CURRENT_TIMESTAMP + INTERVAL '12 days', 45.00, 30)
                """
            ),
            {
                "target_id": target_event_id,
                "target_code": target_code,
                "existing_id": existing_event_id,
                "existing_code": existing_code,
            },
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.put(
            f"/api/events/{target_event_id}",
            json={
                "event_code": existing_code,
                "name": "Attempted Rename",
                "venue": "First Hall",
                "category": "concert",
                "date_time": (datetime.now(timezone.utc) + timedelta(days=10)).isoformat(),
                "ticket_price": "25.00",
                "seats_available": 20,
            },
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 409
        with engine.connect() as connection:
            events = connection.execute(
                text(
                    """
                    SELECT id, event_code, name
                    FROM events
                    WHERE id IN (:target_id, :existing_id)
                    ORDER BY event_code
                    """
                ),
                {"target_id": target_event_id, "existing_id": existing_event_id},
            ).mappings().all()

        by_id = {str(event["id"]): event for event in events}
        assert by_id[str(target_event_id)]["event_code"] == target_code
        assert by_id[str(target_event_id)]["name"] == "Target Event"
        assert by_id[str(existing_event_id)]["event_code"] == existing_code
        assert by_id[str(existing_event_id)]["name"] == "Existing Event"
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM events WHERE id IN (:target_id, :existing_id)"),
                {"target_id": target_event_id, "existing_id": existing_event_id},
            )
            connection.execute(
                text("DELETE FROM users WHERE email = :email"),
                {"email": email},
            )
        engine.dispose()


def test_admin_cannot_create_event_with_duplicate_event_code(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    suffix = uuid4().hex
    existing_event_id = uuid4()
    event_code = f"DUPLICATE-{suffix}"
    email = f"duplicate-code-admin-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Duplicate Code Admin", "email": email, "password": password},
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
            text("UPDATE users SET role = 'admin' WHERE email = :email"),
            {"email": email},
        )
        connection.execute(
            text(
                """
                INSERT INTO events (
                    id, event_code, name, venue, category, date_time,
                    ticket_price, seats_available
                ) VALUES (
                    :event_id, :event_code, 'Original Event', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '10 days', 25.00, 20
                )
                """
            ),
            {"event_id": existing_event_id, "event_code": event_code},
        )

    try:
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.post(
            "/api/events",
            json={
                "event_code": event_code,
                "name": "Duplicate Event",
                "venue": "Second Hall",
                "category": "conference",
                "date_time": (datetime.now(timezone.utc) + timedelta(days=12)).isoformat(),
                "ticket_price": "45.00",
                "seats_available": 30,
            },
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 409
        with engine.connect() as connection:
            events = connection.execute(
                text(
                    "SELECT id, name FROM events WHERE event_code = :event_code"
                ),
                {"event_code": event_code},
            ).mappings().all()
        assert len(events) == 1
        assert str(events[0]["id"]) == str(existing_event_id)
        assert events[0]["name"] == "Original Event"
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM events WHERE id = :event_id"),
                {"event_id": existing_event_id},
            )
            connection.execute(
                text("DELETE FROM users WHERE email = :email"),
                {"email": email},
            )
        engine.dispose()


def test_regular_user_cannot_update_delete_or_add_event_seats(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    suffix = uuid4().hex
    event_id = uuid4()
    event_code = f"PROTECTED-{suffix}"
    email = f"regular-action-user-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Regular Action User", "email": email, "password": password},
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
                    :event_id, :event_code, 'Protected Event', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '10 days', 25.00, 20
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
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        update_response = client.put(
            f"/api/events/{event_id}",
            json={
                "event_code": event_code,
                "name": "Unauthorized Update",
                "venue": "Main Hall",
                "category": "concert",
                "date_time": (datetime.now(timezone.utc) + timedelta(days=10)).isoformat(),
                "ticket_price": "25.00",
                "seats_available": 20,
            },
            headers=headers,
        )
        delete_response = client.delete(
            f"/api/events/{event_id}", headers=headers
        )
        add_seats_response = client.post(
            f"/api/events/{event_id}/add-seats",
            json={"seats": 50},
            headers=headers,
        )

        assert update_response.status_code == 403
        assert delete_response.status_code == 403
        assert add_seats_response.status_code == 403
        with engine.connect() as connection:
            event = connection.execute(
                text("SELECT name, seats_available FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).mappings().one()
        assert event["name"] == "Protected Event"
        assert event["seats_available"] == 20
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


def test_admin_cannot_delete_event_with_existing_bookings(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-for-event-ticket-kata")
    suffix = uuid4().hex
    event_id = uuid4()
    booking_id = uuid4()
    event_code = f"BOOKED-EVENT-{suffix}"
    email = f"booked-event-admin-{suffix}@example.com"
    password = "StrongTestPassword123!"
    client = TestClient(app, raise_server_exceptions=False)

    registration = client.post(
        "/api/auth/register",
        json={"name": "Booked Event Admin", "email": email, "password": password},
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
            text("UPDATE users SET role = 'admin' WHERE email = :email"),
            {"email": email},
        )
        connection.execute(
            text(
                """
                INSERT INTO events (
                    id, event_code, name, venue, category, date_time,
                    ticket_price, seats_available
                ) VALUES (
                    :event_id, :event_code, 'Booked Concert', 'Main Hall',
                    'concert', CURRENT_TIMESTAMP + INTERVAL '10 days', 35.00, 8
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

        response = client.delete(
            f"/api/events/{event_id}",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

        assert response.status_code == 409
        with engine.connect() as connection:
            event_count = connection.execute(
                text("SELECT COUNT(*) FROM events WHERE id = :event_id"),
                {"event_id": event_id},
            ).scalar_one()
            booking_count = connection.execute(
                text("SELECT COUNT(*) FROM bookings WHERE id = :booking_id"),
                {"booking_id": booking_id},
            ).scalar_one()
        assert event_count == 1
        assert booking_count == 1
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
