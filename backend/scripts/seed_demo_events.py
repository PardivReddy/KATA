"""Add a few local events so the discovery screen has demo content."""

import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import create_engine, text


def main() -> None:
    """Insert future demo events once, preserving any existing event data."""
    engine = create_engine(os.environ["DATABASE_URL"])
    starts_at = datetime.now(timezone.utc)
    demo_events = [
        (
            "DEMO-CONCERT-01",
            "Monsoon Sessions",
            "The Courtyard, Bengaluru",
            "concert",
            starts_at + timedelta(days=14),
            Decimal("799.00"),
            120,
        ),
        (
            "DEMO-THEATRE-01",
            "The Last Act",
            "Rangashankara, Bengaluru",
            "theatre",
            starts_at + timedelta(days=21),
            Decimal("499.00"),
            80,
        ),
        (
            "DEMO-CONFERENCE-01",
            "Ideas in Motion",
            "Bangalore International Centre",
            "conference",
            starts_at + timedelta(days=30),
            Decimal("1299.00"),
            200,
        ),
    ]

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
            inserted = 0
            for event in demo_events:
                result = connection.execute(
                    text(
                        """
                        INSERT INTO events (
                            id, event_code, name, venue, category, date_time,
                            ticket_price, seats_available
                        ) VALUES (
                            :id, :event_code, :name, :venue, :category, :date_time,
                            :ticket_price, :seats_available
                        )
                        ON CONFLICT (event_code) DO NOTHING
                        """
                    ),
                    {
                        "id": uuid4(),
                        "event_code": event[0],
                        "name": event[1],
                        "venue": event[2],
                        "category": event[3],
                        "date_time": event[4],
                        "ticket_price": event[5],
                        "seats_available": event[6],
                    },
                )
                inserted += result.rowcount
        print(f"Added {inserted} demo events.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
