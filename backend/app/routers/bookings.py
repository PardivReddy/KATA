from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user_id
from app.repositories.booking_repository import EventUnavailableError
from app.schemas.booking import BookingRequest, BookingResponse
from app.services.booking_service import book_event

router = APIRouter(prefix="/api/events", tags=["bookings"])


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
