import os
from uuid import UUID

from sqlalchemy import create_engine, text


def create_user(user_id: UUID, name: str, email: str, password_hash: str) -> dict:
    """Persist a user and return only fields safe for the API response."""
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id UUID PRIMARY KEY,
                        name VARCHAR(255) NOT NULL,
                        email VARCHAR(320) NOT NULL UNIQUE,
                        password_hash TEXT NOT NULL
                    )
                    """
                )
            )
            row = connection.execute(
                text(
                    """
                    INSERT INTO users (id, name, email, password_hash)
                    VALUES (:id, :name, :email, :password_hash)
                    RETURNING id, name, email
                    """
                ),
                {
                    "id": user_id,
                    "name": name,
                    "email": email,
                    "password_hash": password_hash,
                },
            ).mappings().one()
            return dict(row)
    finally:
        engine.dispose()
