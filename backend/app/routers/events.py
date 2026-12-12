from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, Query

from app.core.security import get_current_user_id
from app.schemas.event import EventResponse
from app.services.event_service import (
    get_upcoming_events,
    search_upcoming_events,
)

router = APIRouter(prefix="/api/events", tags=["events"])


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
