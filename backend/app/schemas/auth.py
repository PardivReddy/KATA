from uuid import UUID

from pydantic import BaseModel, EmailStr


class UserRegistration(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserProfile(BaseModel):
    id: UUID
    name: str
    email: EmailStr
