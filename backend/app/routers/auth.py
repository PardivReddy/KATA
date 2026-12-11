from fastapi import APIRouter, status

from app.schemas.auth import UserProfile, UserRegistration
from app.services.auth_service import register_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserProfile,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: UserRegistration) -> UserProfile:
    user = register_user(payload.name, str(payload.email), payload.password)
    return UserProfile(**user)
