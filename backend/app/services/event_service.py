from datetime import datetime
from decimal import Decimal
from uuid import UUID

from app.repositories.event_repository import create_event as persist_event
from app.repositories.event_repository import add_event_seats as persist_seat_addition
from app.repositories.event_repository import delete_event as persist_event_delete
from app.repositories.event_repository import list_upcoming_events
from app.repositories.event_repository import update_event as persist_event_update


def create_new_event(event: dict) -> dict:
    """Create an event using the repository's persistence boundary."""
    return persist_event(event)


def update_existing_event(event_id: UUID, event: dict) -> dict:
    """Update an event using the repository's persistence boundary."""
    return persist_event_update(event_id, event)


def delete_existing_event(event_id: UUID) -> None:
    """Delete an event through the repository's persistence boundary."""
    persist_event_delete(event_id)


def add_seats_to_event(event_id: UUID, seats: int) -> dict:
    """Increase event inventory through the repository's persistence boundary."""
    return persist_seat_addition(event_id, seats)


def get_upcoming_events() -> list[dict]:
    """Expose only events that have not started yet."""
    return list_upcoming_events()


def search_upcoming_events(
    category: str | None = None,
    name: str | None = None,
    venue: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
) -> list[dict]:
    """Apply supported filters while keeping results limited to future events."""
    return list_upcoming_events(
        category=category,
        name=name,
        venue=venue,
        date_from=date_from,
        date_to=date_to,
        min_price=min_price,
        max_price=max_price,
    )
