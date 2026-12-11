from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class EventResponse(BaseModel):
    id: UUID
    event_code: str
    name: str
    venue: str
    category: str
    date_time: datetime
    ticket_price: Decimal
    seats_available: int
