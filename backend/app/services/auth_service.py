import os
from uuid import UUID, uuid4

import bcrypt
import jwt
from sqlalchemy.exc import IntegrityError

from app.repositories.user_repository import (
    create_user,
    find_user_for_authentication,
    get_user_role as load_user_role,
)


class DuplicateEmailError(Exception):
    """Signal that registration conflicts with an existing email address."""


class InvalidCredentialsError(Exception):
    """Signal that an email and password do not match a registered user."""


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

    token = jwt.encode(
        {"sub": str(user["id"])},
        os.environ["JWT_SECRET_KEY"],
        algorithm="HS256",
    )
    return {"access_token": token, "token_type": "bearer"}
