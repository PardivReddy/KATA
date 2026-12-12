import os
from secrets import token_bytes
from uuid import UUID, uuid4

import bcrypt
import jwt
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token as google_id_token
from sqlalchemy.exc import IntegrityError

from app.repositories.user_repository import (
    create_user,
    find_or_create_google_user,
    find_user_for_authentication,
    get_user_role as load_user_role,
)


class DuplicateEmailError(Exception):
    """Signal that registration conflicts with an existing email address."""


class InvalidCredentialsError(Exception):
    """Signal that an email and password do not match a registered user."""


class InvalidGoogleCredentialError(Exception):
    """Signal that a Google credential is missing, invalid, or unverified."""


class GoogleAuthNotConfiguredError(Exception):
    """Signal that this deployment has no Google OAuth client configured."""


def get_user_role(user_id: UUID) -> str | None:
    """Look up the persisted role associated with an authenticated user."""
    return load_user_role(user_id)


def register_user(name: str, email: str, password: str) -> dict:
    """Hash credentials before persisting a newly registered user."""
    password_hash = bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt()
    ).decode("utf-8")
    try:
        return create_user(uuid4(), name, email, password_hash)
    except IntegrityError as error:
        constraint_name = getattr(
            getattr(error.orig, "diag", None), "constraint_name", None
        )
        if constraint_name != "users_email_key":
            raise
        raise DuplicateEmailError("Email is already registered") from error


def login_user(email: str, password: str) -> dict:
    """Verify stored credentials and issue a signed bearer token."""
    user = find_user_for_authentication(email)
    if user is None or not bcrypt.checkpw(
        password.encode("utf-8"), user["password_hash"].encode("utf-8")
    ):
        raise InvalidCredentialsError

    return _issue_access_token(user["id"])


def login_with_google(credential: str) -> dict:
    """Verify Google's signed identity token before issuing an app session."""
    client_id = os.environ.get("GOOGLE_CLIENT_ID")
    if not client_id:
        raise GoogleAuthNotConfiguredError

    try:
        claims = google_id_token.verify_oauth2_token(
            credential,
            GoogleRequest(),
            client_id,
        )
    except (GoogleAuthError, ValueError) as error:
        raise InvalidGoogleCredentialError from error

    email = claims.get("email")
    if not isinstance(email, str) or claims.get("email_verified") is not True:
        raise InvalidGoogleCredentialError

    name = claims.get("name") or email.partition("@")[0]
    password_hash = bcrypt.hashpw(token_bytes(48), bcrypt.gensalt()).decode("utf-8")
    user = find_or_create_google_user(uuid4(), name, email, password_hash)
    return {
        **_issue_access_token(user["id"]),
        "name": user["name"],
        "email": user["email"],
    }


def _issue_access_token(user_id: UUID) -> dict:
    token = jwt.encode(
        {"sub": str(user_id)},
        os.environ["JWT_SECRET_KEY"],
        algorithm="HS256",
    )
    return {"access_token": token, "token_type": "bearer"}
