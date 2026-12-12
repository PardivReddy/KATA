from uuid import UUID

from app.repositories.booking_repository import create_booking, list_user_bookings


def book_event(user_id: UUID, event_id: UUID, tickets: int) -> dict:
    """Create a user's booking through the transactional persistence boundary."""
    return create_booking(user_id, event_id, tickets)


def get_user_bookings(user_id: UUID) -> list[dict]:
    """Return the authenticated user's booking history."""
    return list_user_bookings(user_id)
