from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user_id
from app.repositories.booking_repository import (
    BookingNotCancellableError,
    EventUnavailableError,
)
from app.schemas.booking import BookingRequest, BookingResponse
from app.services.booking_service import (
    book_event,
    cancel_user_booking,
    get_user_bookings,
)

router = APIRouter(prefix="/api/events", tags=["bookings"])
user_bookings_router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.post(
    "/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event_booking(
    event_id: UUID,
    payload: BookingRequest,
    current_user_id: str = Depends(get_current_user_id),
) -> BookingResponse:
    try:
        booking = book_event(UUID(current_user_id), event_id, payload.tickets)
    except EventUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event is unavailable or has insufficient seats",
        ) from error
    return BookingResponse(**booking)


@user_bookings_router.get("/me", response_model=list[BookingResponse])
def list_my_bookings(
    current_user_id: str = Depends(get_current_user_id),
) -> list[BookingResponse]:
    bookings = get_user_bookings(UUID(current_user_id))
    return [BookingResponse(**booking) for booking in bookings]


@user_bookings_router.post(
    "/{booking_id}/cancel",
    response_model=BookingResponse,
)
def cancel_my_booking(
    booking_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
) -> BookingResponse:
    try:
        booking = cancel_user_booking(UUID(current_user_id), booking_id)
    except BookingNotCancellableError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Booking cannot be cancelled",
        ) from error
    return BookingResponse(**booking)
