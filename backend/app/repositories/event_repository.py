import os
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError


class DuplicateEventCodeError(Exception):
    """Signal that an event code is already in use."""


class EventNotFoundError(Exception):
    """Signal that an event being updated does not exist."""


class EventHasBookingsError(Exception):
    """Signal that an event cannot be deleted while bookings refer to it."""


def create_event(event: dict) -> dict:
    """Persist a new event and return its API fields."""
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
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
            try:
                row = connection.execute(
                    text(
                        """
                        INSERT INTO events (
                            id, event_code, name, venue, category, date_time,
                            ticket_price, seats_available
                        ) VALUES (
                            :id, :event_code, :name, :venue, :category, :date_time,
                            :ticket_price, :seats_available
                        )
                        RETURNING id, event_code, name, venue, category, date_time,
                                  ticket_price, seats_available
                        """
                    ),
                    {"id": uuid4(), **event},
                ).mappings().one()
            except IntegrityError as error:
                constraint_name = getattr(
                    getattr(error.orig, "diag", None), "constraint_name", None
                )
                if constraint_name != "events_event_code_key":
                    raise
                raise DuplicateEventCodeError from error
            return dict(row)
    finally:
        engine.dispose()


def update_event(event_id: UUID, event: dict) -> dict:
    """Replace an event's editable details and return its saved representation."""
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with engine.begin() as connection:
            try:
                row = connection.execute(
                    text(
                        """
                        UPDATE events
                        SET event_code = :event_code,
                            name = :name,
                            venue = :venue,
                            category = :category,
                            date_time = :date_time,
                            ticket_price = :ticket_price,
                            seats_available = :seats_available
                        WHERE id = :event_id
                        RETURNING id, event_code, name, venue, category, date_time,
                                  ticket_price, seats_available
                        """
                    ),
                    {"event_id": event_id, **event},
                ).mappings().one_or_none()
            except IntegrityError as error:
                constraint_name = getattr(
                    getattr(error.orig, "diag", None), "constraint_name", None
                )
                if constraint_name != "events_event_code_key":
                    raise
                raise DuplicateEventCodeError from error
            if row is None:
                raise EventNotFoundError
            return dict(row)
    finally:
        engine.dispose()


def delete_event(event_id: UUID) -> None:
    """Delete an event by its stable identifier."""
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with engine.begin() as connection:
            try:
                deleted_id = connection.execute(
                    text("DELETE FROM events WHERE id = :event_id RETURNING id"),
                    {"event_id": event_id},
                ).scalar_one_or_none()
            except IntegrityError as error:
                constraint_name = getattr(
                    getattr(error.orig, "diag", None), "constraint_name", None
                )
                if constraint_name != "bookings_event_id_fkey":
                    raise
                raise EventHasBookingsError from error
            if deleted_id is None:
                raise EventNotFoundError
    finally:
        engine.dispose()


def add_event_seats(event_id: UUID, seats: int) -> dict:
    """Increase an event's inventory without overwriting existing availability."""
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with engine.begin() as connection:
            row = connection.execute(
                text(
                    """
                    UPDATE events
                    SET seats_available = seats_available + :seats
                    WHERE id = :event_id
                    RETURNING id, event_code, name, venue, category, date_time,
                              ticket_price, seats_available
                    """
                ),
                {"event_id": event_id, "seats": seats},
            ).mappings().one_or_none()
            if row is None:
                raise EventNotFoundError
            return dict(row)
    finally:
        engine.dispose()


def list_upcoming_events(
    category: str | None = None,
    name: str | None = None,
    venue: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
) -> list[dict]:
    """Read future events in start-time order with optional filters."""
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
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
            conditions = ["date_time > CURRENT_TIMESTAMP"]
            parameters = {}
            if category is not None:
                conditions.append("category = :category")
                parameters["category"] = category
            if name is not None:
                conditions.append("name ILIKE :name")
                parameters["name"] = f"%{name}%"
            if venue is not None:
                conditions.append("venue ILIKE :venue")
                parameters["venue"] = f"%{venue}%"
            if date_from is not None:
                conditions.append("date_time >= :date_from")
                parameters["date_from"] = date_from
            if date_to is not None:
                conditions.append("date_time <= :date_to")
                parameters["date_to"] = date_to
            if min_price is not None:
                conditions.append("ticket_price >= :min_price")
                parameters["min_price"] = min_price
            if max_price is not None:
                conditions.append("ticket_price <= :max_price")
                parameters["max_price"] = max_price
            rows = connection.execute(
                text(
                    f"""
                    SELECT id, event_code, name, venue, category, date_time,
                           ticket_price, seats_available
                    FROM events
                    WHERE {' AND '.join(conditions)}
                    ORDER BY date_time ASC
                    """
                ),
                parameters,
            ).mappings().all()
            return [dict(row) for row in rows]
    finally:
        engine.dispose()
