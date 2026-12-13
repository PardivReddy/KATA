from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user_id
from app.domain.errors import (
    DuplicateEmailError,
    GoogleAuthNotConfiguredError,
    InvalidCredentialsError,
    InvalidGoogleCredentialError,
)
from app.schemas.auth import (
    GoogleLoginRequest,
    GoogleTokenResponse,
    LoginRequest,
    TokenResponse,
    UserRoleResponse,
    UserProfile,
    UserRegistration,
)
from app.services.auth_service import (
    get_user_role,
    login_with_google,
    login_user,
    register_user,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/me", response_model=UserRoleResponse)
def current_user_role(
    current_user_id: str = Depends(get_current_user_id),
) -> UserRoleResponse:
    role = get_user_role(UUID(current_user_id))
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User no longer exists",
        )
    return UserRoleResponse(role=role)


@router.post(
    "/register",
    response_model=UserProfile,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: UserRegistration) -> UserProfile:
    try:
        user = register_user(payload.name, str(payload.email), payload.password)
    except DuplicateEmailError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
    return UserProfile(**user)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest) -> TokenResponse:
    try:
        token = login_user(str(payload.email), payload.password)
    except InvalidCredentialsError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        ) from error
    return TokenResponse(**token)


@router.post("/google", response_model=GoogleTokenResponse)
def google_login(payload: GoogleLoginRequest) -> GoogleTokenResponse:
    try:
        session = login_with_google(payload.credential)
    except InvalidGoogleCredentialError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google credential is invalid or its email is not verified",
        ) from error
    except GoogleAuthNotConfiguredError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured",
        ) from error
    return GoogleTokenResponse(**session)
