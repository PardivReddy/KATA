from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class EventCreate(BaseModel):
    event_code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=255)
    venue: str = Field(min_length=1, max_length=255)
    category: str = Field(min_length=1, max_length=50)
    date_time: datetime
    ticket_price: Decimal = Field(ge=0)
    seats_available: int = Field(ge=0)


class AddSeatsRequest(BaseModel):
    seats: int = Field(ge=1)


class EventResponse(BaseModel):
    id: UUID
    event_code: str
    name: str
    venue: str
    category: str
    date_time: datetime
    ticket_price: Decimal
    seats_available: int
