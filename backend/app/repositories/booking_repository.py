import os
from uuid import UUID, uuid4

from sqlalchemy import create_engine, text


class EventUnavailableError(Exception):
    """Signal that an event cannot accept the requested tickets."""


class BookingNotCancellableError(Exception):
    """Signal that a booking is not owned by the user or can no longer be cancelled."""


def _ensure_booking_tables(connection) -> None:
    """Prepare empty databases so authenticated booking views can start empty."""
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


def create_booking(user_id: UUID, event_id: UUID, tickets: int) -> dict:
    """Reserve seats and persist their price together to avoid partial bookings."""
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with engine.begin() as connection:
            _ensure_booking_tables(connection)
            event = connection.execute(
                text(
                    """
                    UPDATE events
                    SET seats_available = seats_available - :tickets
                    WHERE id = :event_id
                      AND date_time > CURRENT_TIMESTAMP
                      AND seats_available >= :tickets
                    RETURNING ticket_price
                    """
                ),
                {"event_id": event_id, "tickets": tickets},
            ).mappings().one_or_none()
            if event is None:
                raise EventUnavailableError

            booking = connection.execute(
                text(
                    """
                    INSERT INTO bookings (
                        id, user_id, event_id, tickets, total_price, booked_at, status
                    ) VALUES (
                        :id, :user_id, :event_id, :tickets,
                        :total_price, CURRENT_TIMESTAMP, 'confirmed'
                    )
                    RETURNING id, user_id, event_id, tickets, total_price,
                              booked_at, status
                    """
                ),
                {
                    "id": uuid4(),
                    "user_id": user_id,
                    "event_id": event_id,
                    "tickets": tickets,
                    "total_price": event["ticket_price"] * tickets,
                },
            ).mappings().one()
            return dict(booking)
    finally:
        engine.dispose()


def list_user_bookings(user_id: UUID) -> list[dict]:
    """Read only the bookings owned by the authenticated user."""
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with engine.begin() as connection:
            _ensure_booking_tables(connection)
            rows = connection.execute(
                text(
                    """
                    SELECT id, user_id, event_id, tickets, total_price, booked_at, status
                    FROM bookings
                    WHERE user_id = :user_id
                    ORDER BY booked_at DESC
                    """
                ),
                {"user_id": user_id},
            ).mappings().all()
            return [dict(row) for row in rows]
    finally:
        engine.dispose()


def cancel_booking(user_id: UUID, booking_id: UUID) -> dict:
    """Cancel an eligible booking and restore its seats as one transaction."""
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with engine.begin() as connection:
            _ensure_booking_tables(connection)
            booking = connection.execute(
                text(
                    """
                    UPDATE bookings AS booking
                    SET status = 'cancelled'
                    FROM events AS event
                    WHERE booking.id = :booking_id
                      AND booking.user_id = :user_id
                      AND booking.status = 'confirmed'
                      AND booking.event_id = event.id
                      AND event.date_time > CURRENT_TIMESTAMP
                    RETURNING booking.id, booking.user_id, booking.event_id,
                              booking.tickets, booking.total_price,
                              booking.booked_at, booking.status
                    """
                ),
                {"booking_id": booking_id, "user_id": user_id},
            ).mappings().one_or_none()
            if booking is None:
                raise BookingNotCancellableError

            connection.execute(
                text(
                    """
                    UPDATE events
                    SET seats_available = seats_available + :tickets
                    WHERE id = :event_id
                    """
                ),
                {"tickets": booking["tickets"], "event_id": booking["event_id"]},
            )
            return dict(booking)
    finally:
        engine.dispose()
