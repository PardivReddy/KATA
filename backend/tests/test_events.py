import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.main import app


def test_list_events_returns_only_upcoming_events(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    secret = "test-jwt-secret-for-event-ticket-kata"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)

    suffix = uuid4().hex
    email = f"events-tester-{suffix}@example.com"
    password = "StrongTestPassword123!"
    future_code = f"FUT-{suffix}"
    past_code = f"PST-{suffix}"
    client = TestClient(app)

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
                    :id, :event_code, :name, :venue, :category, :date_time,
                    :ticket_price, :seats_available
                )
                """
            ),
            [
                {
                    "id": uuid4(),
                    "event_code": future_code,
                    "name": "Future Concert",
                    "venue": "Main Hall",
                    "category": "concert",
                    "date_time": datetime.now(timezone.utc) + timedelta(days=2),
                    "ticket_price": 25.50,
                    "seats_available": 100,
                },
                {
                    "id": uuid4(),
                    "event_code": past_code,
                    "name": "Past Concert",
                    "venue": "Main Hall",
                    "category": "concert",
                    "date_time": datetime.now(timezone.utc) - timedelta(days=2),
                    "ticket_price": 25.50,
                    "seats_available": 100,
                },
            ],
        )

    try:
        registration = client.post(
            "/api/auth/register",
            json={"name": "Events Tester", "email": email, "password": password},
        )
        assert registration.status_code == 201

        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.get(
            "/api/events",
            headers={
                "Authorization": f"Bearer {login.json()['access_token']}"
            },
        )

        assert response.status_code == 200
        event_codes = {event["event_code"] for event in response.json()}
        assert future_code in event_codes
        assert past_code not in event_codes
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM events WHERE event_code IN (:future, :past)"),
                {"future": future_code, "past": past_code},
            )
        engine.dispose()


def test_search_events_filters_by_category(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    secret = "test-jwt-secret-for-event-ticket-kata"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)

    suffix = uuid4().hex
    email = f"search-tester-{suffix}@example.com"
    password = "StrongTestPassword123!"
    concert_code = f"CON-{suffix}"
    conference_code = f"CONF-{suffix}"
    client = TestClient(app)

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
                    :id, :event_code, :name, :venue, :category, :date_time,
                    :ticket_price, :seats_available
                )
                """
            ),
            [
                {
                    "id": uuid4(),
                    "event_code": concert_code,
                    "name": "Category Test Concert",
                    "venue": "Main Hall",
                    "category": "concert",
                    "date_time": datetime.now(timezone.utc) + timedelta(days=3),
                    "ticket_price": 25.50,
                    "seats_available": 100,
                },
                {
                    "id": uuid4(),
                    "event_code": conference_code,
                    "name": "Category Test Conference",
                    "venue": "Conference Center",
                    "category": "conference",
                    "date_time": datetime.now(timezone.utc) + timedelta(days=4),
                    "ticket_price": 50.00,
                    "seats_available": 200,
                },
            ],
        )

    try:
        registration = client.post(
            "/api/auth/register",
            json={"name": "Search Tester", "email": email, "password": password},
        )
        assert registration.status_code == 201

        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.get(
            "/api/events/search",
            params={"category": "concert"},
            headers={
                "Authorization": f"Bearer {login.json()['access_token']}"
            },
        )

        assert response.status_code == 200
        event_codes = {event["event_code"] for event in response.json()}
        assert concert_code in event_codes
        assert conference_code not in event_codes
    finally:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "DELETE FROM events WHERE event_code IN (:concert, :conference)"
                ),
                {"concert": concert_code, "conference": conference_code},
            )
        engine.dispose()


def test_search_events_matches_name_case_insensitively(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    secret = "test-jwt-secret-for-event-ticket-kata"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)

    suffix = uuid4().hex
    email = f"name-search-{suffix}@example.com"
    password = "StrongTestPassword123!"
    matching_code = f"NAME-{suffix}"
    other_code = f"OTHER-{suffix}"
    client = TestClient(app)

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
                    :id, :event_code, :name, :venue, :category, :date_time,
                    :ticket_price, :seats_available
                )
                """
            ),
            [
                {
                    "id": uuid4(),
                    "event_code": matching_code,
                    "name": "City Symphony Night",
                    "venue": "Main Hall",
                    "category": "concert",
                    "date_time": datetime.now(timezone.utc) + timedelta(days=3),
                    "ticket_price": 25.50,
                    "seats_available": 100,
                },
                {
                    "id": uuid4(),
                    "event_code": other_code,
                    "name": "Rock Night",
                    "venue": "Arena",
                    "category": "concert",
                    "date_time": datetime.now(timezone.utc) + timedelta(days=4),
                    "ticket_price": 30.00,
                    "seats_available": 150,
                },
            ],
        )

    try:
        registration = client.post(
            "/api/auth/register",
            json={"name": "Name Searcher", "email": email, "password": password},
        )
        assert registration.status_code == 201

        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.get(
            "/api/events/search",
            params={"name": "symphony"},
            headers={
                "Authorization": f"Bearer {login.json()['access_token']}"
            },
        )

        assert response.status_code == 200
        event_codes = {event["event_code"] for event in response.json()}
        assert matching_code in event_codes
        assert other_code not in event_codes
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM events WHERE event_code IN (:matching, :other)"),
                {"matching": matching_code, "other": other_code},
            )
        engine.dispose()


def test_search_events_matches_venue_case_insensitively(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    secret = "test-jwt-secret-for-event-ticket-kata"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)

    suffix = uuid4().hex
    email = f"venue-search-{suffix}@example.com"
    password = "StrongTestPassword123!"
    matching_code = f"VEN-{suffix}"
    other_code = f"OTHER-{suffix}"
    client = TestClient(app)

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
                    :id, :event_code, :name, :venue, :category, :date_time,
                    :ticket_price, :seats_available
                )
                """
            ),
            [
                {
                    "id": uuid4(),
                    "event_code": matching_code,
                    "name": "Venue Search Concert",
                    "venue": "Riverfront Stadium",
                    "category": "concert",
                    "date_time": datetime.now(timezone.utc) + timedelta(days=3),
                    "ticket_price": 25.50,
                    "seats_available": 100,
                },
                {
                    "id": uuid4(),
                    "event_code": other_code,
                    "name": "Venue Search Conference",
                    "venue": "City Arena",
                    "category": "conference",
                    "date_time": datetime.now(timezone.utc) + timedelta(days=4),
                    "ticket_price": 50.00,
                    "seats_available": 200,
                },
            ],
        )

    try:
        registration = client.post(
            "/api/auth/register",
            json={"name": "Venue Searcher", "email": email, "password": password},
        )
        assert registration.status_code == 201

        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.get(
            "/api/events/search",
            params={"venue": "stadium"},
            headers={
                "Authorization": f"Bearer {login.json()['access_token']}"
            },
        )

        assert response.status_code == 200
        event_codes = {event["event_code"] for event in response.json()}
        assert matching_code in event_codes
        assert other_code not in event_codes
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM events WHERE event_code IN (:matching, :other)"),
                {"matching": matching_code, "other": other_code},
            )
        engine.dispose()


def test_search_events_filters_by_date_range(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    secret = "test-jwt-secret-for-event-ticket-kata"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)

    suffix = uuid4().hex
    email = f"date-search-{suffix}@example.com"
    password = "StrongTestPassword123!"
    in_range_code = f"DATE-{suffix}"
    outside_range_code = f"LATE-{suffix}"
    now = datetime.now(timezone.utc)
    date_from = now + timedelta(days=1)
    date_to = now + timedelta(days=4)
    client = TestClient(app)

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
                    :id, :event_code, :name, :venue, :category, :date_time,
                    :ticket_price, :seats_available
                )
                """
            ),
            [
                {
                    "id": uuid4(),
                    "event_code": in_range_code,
                    "name": "Date Range Concert",
                    "venue": "Main Hall",
                    "category": "concert",
                    "date_time": now + timedelta(days=2),
                    "ticket_price": 25.50,
                    "seats_available": 100,
                },
                {
                    "id": uuid4(),
                    "event_code": outside_range_code,
                    "name": "Later Date Concert",
                    "venue": "Main Hall",
                    "category": "concert",
                    "date_time": now + timedelta(days=6),
                    "ticket_price": 25.50,
                    "seats_available": 100,
                },
            ],
        )

    try:
        registration = client.post(
            "/api/auth/register",
            json={"name": "Date Searcher", "email": email, "password": password},
        )
        assert registration.status_code == 201

        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.get(
            "/api/events/search",
            params={
                "date_from": date_from.isoformat(),
                "date_to": date_to.isoformat(),
            },
            headers={
                "Authorization": f"Bearer {login.json()['access_token']}"
            },
        )

        assert response.status_code == 200
        event_codes = {event["event_code"] for event in response.json()}
        assert in_range_code in event_codes
        assert outside_range_code not in event_codes
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM events WHERE event_code IN (:inside, :outside)"),
                {"inside": in_range_code, "outside": outside_range_code},
            )
        engine.dispose()


def test_search_events_filters_by_ticket_price_range(monkeypatch):
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url)
    secret = "test-jwt-secret-for-event-ticket-kata"
    monkeypatch.setenv("JWT_SECRET_KEY", secret)

    suffix = uuid4().hex
    email = f"price-search-{suffix}@example.com"
    password = "StrongTestPassword123!"
    in_range_code = f"PRICE-{suffix}"
    outside_range_code = f"COSTLY-{suffix}"
    client = TestClient(app)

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
                    :id, :event_code, :name, :venue, :category, :date_time,
                    :ticket_price, :seats_available
                )
                """
            ),
            [
                {
                    "id": uuid4(),
                    "event_code": in_range_code,
                    "name": "Affordable Concert",
                    "venue": "Main Hall",
                    "category": "concert",
                    "date_time": datetime.now(timezone.utc) + timedelta(days=3),
                    "ticket_price": 35.00,
                    "seats_available": 100,
                },
                {
                    "id": uuid4(),
                    "event_code": outside_range_code,
                    "name": "Premium Concert",
                    "venue": "Grand Hall",
                    "category": "concert",
                    "date_time": datetime.now(timezone.utc) + timedelta(days=4),
                    "ticket_price": 120.00,
                    "seats_available": 100,
                },
            ],
        )

    try:
        registration = client.post(
            "/api/auth/register",
            json={"name": "Price Searcher", "email": email, "password": password},
        )
        assert registration.status_code == 201

        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200

        response = client.get(
            "/api/events/search",
            params={"min_price": "20", "max_price": "50"},
            headers={
                "Authorization": f"Bearer {login.json()['access_token']}"
            },
        )

        assert response.status_code == 200
        event_codes = {event["event_code"] for event in response.json()}
        assert in_range_code in event_codes
        assert outside_range_code not in event_codes
    finally:
        with engine.begin() as connection:
            connection.execute(
                text("DELETE FROM events WHERE event_code IN (:inside, :outside)"),
                {"inside": in_range_code, "outside": outside_range_code},
            )
        engine.dispose()
