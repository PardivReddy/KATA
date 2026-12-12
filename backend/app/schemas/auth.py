from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserRegistration(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserProfile(BaseModel):
    id: UUID
    name: str
    email: EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=1, max_length=8192)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


class GoogleTokenResponse(TokenResponse):
    name: str
    email: EmailStr


class UserRoleResponse(BaseModel):
    role: str
