import os
from datetime import datetime
from decimal import Decimal

from sqlalchemy import create_engine, text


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
