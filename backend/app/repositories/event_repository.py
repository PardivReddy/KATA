import os

from sqlalchemy import create_engine, text


def list_upcoming_events() -> list[dict]:
    """Read future events in start-time order for the listing endpoint."""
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
            rows = connection.execute(
                text(
                    """
                    SELECT id, event_code, name, venue, category, date_time,
                           ticket_price, seats_available
                    FROM events
                    WHERE date_time > CURRENT_TIMESTAMP
                    ORDER BY date_time ASC
                    """
                )
            ).mappings().all()
            return [dict(row) for row in rows]
    finally:
        engine.dispose()
