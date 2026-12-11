from app.repositories.event_repository import list_upcoming_events


def get_upcoming_events() -> list[dict]:
    """Expose only events that have not started yet."""
    return list_upcoming_events()


def search_upcoming_events(
    category: str | None = None,
    name: str | None = None,
    venue: str | None = None,
) -> list[dict]:
    """Apply supported filters while keeping results limited to future events."""
    return list_upcoming_events(category=category, name=name, venue=venue)
