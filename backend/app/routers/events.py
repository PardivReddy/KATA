from datetime import datetime
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.core.security import get_current_user_id
from app.repositories.event_repository import (
    DuplicateEventCodeError,
    EventHasBookingsError,
    EventNotFoundError,
)
from app.schemas.event import AddSeatsRequest, EventCreate, EventResponse
from app.services.auth_service import get_user_role
from app.services.event_service import (
    create_new_event,
    delete_existing_event,
    add_seats_to_event,
    get_upcoming_events,
    search_upcoming_events,
    update_existing_event,
)

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    current_user_id: str = Depends(get_current_user_id),
) -> EventResponse:
    if get_user_role(UUID(current_user_id)) != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    try:
        event = create_new_event(payload.model_dump())
    except DuplicateEventCodeError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event code already exists",
        ) from error
    return EventResponse(**event)


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: UUID,
    payload: EventCreate,
    current_user_id: str = Depends(get_current_user_id),
) -> EventResponse:
    if get_user_role(UUID(current_user_id)) != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    try:
        event = update_existing_event(event_id, payload.model_dump())
    except EventNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        ) from error
    except DuplicateEventCodeError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event code already exists",
        ) from error
    return EventResponse(**event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: UUID,
    current_user_id: str = Depends(get_current_user_id),
) -> Response:
    if get_user_role(UUID(current_user_id)) != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    try:
        delete_existing_event(event_id)
    except EventHasBookingsError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete an event with existing bookings",
        ) from error
    except EventNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        ) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_event_seats(
    event_id: UUID,
    payload: AddSeatsRequest,
    current_user_id: str = Depends(get_current_user_id),
) -> EventResponse:
    if get_user_role(UUID(current_user_id)) != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    try:
        event = add_seats_to_event(event_id, payload.seats)
    except EventNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        ) from error
    return EventResponse(**event)


@router.get("/search", response_model=list[EventResponse])
def search_events(
    category: str | None = Query(None, min_length=1),
    name: str | None = Query(None, min_length=1),
    venue: str | None = Query(None, min_length=1),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
    min_price: Decimal | None = Query(None, ge=0),
    max_price: Decimal | None = Query(None, ge=0),
    _current_user_id: str = Depends(get_current_user_id),
) -> list[EventResponse]:
    events = search_upcoming_events(
        category=category,
        name=name,
        venue=venue,
        date_from=date_from,
        date_to=date_to,
        min_price=min_price,
        max_price=max_price,
    )
    return [EventResponse(**event) for event in events]


@router.get("", response_model=list[EventResponse])
def list_events(
    _current_user_id: str = Depends(get_current_user_id),
) -> list[EventResponse]:
    return [EventResponse(**event) for event in get_upcoming_events()]
