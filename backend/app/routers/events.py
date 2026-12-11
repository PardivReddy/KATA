from fastapi import APIRouter, Depends

from app.core.security import get_current_user_id
from app.schemas.event import EventResponse
from app.services.event_service import get_upcoming_events

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventResponse])
def list_events(
    _current_user_id: str = Depends(get_current_user_id),
) -> list[EventResponse]:
    return [EventResponse(**event) for event in get_upcoming_events()]
