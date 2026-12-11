from app.repositories.event_repository import list_upcoming_events


def get_upcoming_events() -> list[dict]:
    """Expose only events that have not started yet."""
    return list_upcoming_events()


def search_upcoming_events_by_category(category: str) -> list[dict]:
    """Limit upcoming event results to the requested category."""
    return list_upcoming_events(category=category)
