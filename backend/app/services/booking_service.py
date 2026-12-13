from uuid import UUID

from app.domain.errors import BookingNotCancellableError, EventUnavailableError
from app.repositories.booking_repository import (
    cancel_booking,
    create_booking,
    list_user_bookings,
)


def book_event(user_id: UUID, event_id: UUID, tickets: int) -> dict:
    """Create a user's booking through the transactional persistence boundary."""
    return create_booking(user_id, event_id, tickets)


def get_user_bookings(user_id: UUID) -> list[dict]:
    """Return the authenticated user's booking history."""
    return list_user_bookings(user_id)


def cancel_user_booking(user_id: UUID, booking_id: UUID) -> dict:
    """Cancel a booking owned by the authenticated user."""
    return cancel_booking(user_id, booking_id)
