from uuid import uuid4

import bcrypt

from app.repositories.user_repository import create_user


def register_user(name: str, email: str, password: str) -> dict:
    """Hash credentials before persisting a newly registered user."""
    password_hash = bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt()
    ).decode("utf-8")
    return create_user(uuid4(), name, email, password_hash)
