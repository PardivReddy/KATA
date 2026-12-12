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
                        password_hash TEXT NOT NULL,
                        role VARCHAR(20) NOT NULL DEFAULT 'user'
                    )
                    """
                )
            )
            connection.execute(
                text(
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS role "
                    "VARCHAR(20) NOT NULL DEFAULT 'user'"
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


def find_or_create_google_user(
    user_id: UUID,
    name: str,
    email: str,
    password_hash: str,
) -> dict:
    """Reuse an account with Google's verified email or create a local profile."""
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
                        password_hash TEXT NOT NULL,
                        role VARCHAR(20) NOT NULL DEFAULT 'user'
                    )
                    """
                )
            )
            connection.execute(
                text(
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS role "
                    "VARCHAR(20) NOT NULL DEFAULT 'user'"
                )
            )
            connection.execute(
                text(
                    """
                    INSERT INTO users (id, name, email, password_hash)
                    VALUES (:id, :name, :email, :password_hash)
                    ON CONFLICT (email) DO NOTHING
                    """
                ),
                {
                    "id": user_id,
                    "name": name,
                    "email": email,
                    "password_hash": password_hash,
                },
            )
            row = connection.execute(
                text("SELECT id, name, email FROM users WHERE email = :email"),
                {"email": email},
            ).mappings().one()
            return dict(row)
    finally:
        engine.dispose()


def find_user_for_authentication(email: str) -> dict | None:
    """Load only the credential fields needed to verify a login."""
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with engine.connect() as connection:
            row = connection.execute(
                text(
                    """
                    SELECT id, password_hash
                    FROM users
                    WHERE email = :email
                    """
                ),
                {"email": email},
            ).mappings().one_or_none()
            return dict(row) if row else None
    finally:
        engine.dispose()


def get_user_role(user_id: UUID) -> str | None:
    """Read a persisted role before allowing access to admin-only actions."""
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE users ADD COLUMN IF NOT EXISTS role "
                    "VARCHAR(20) NOT NULL DEFAULT 'user'"
                )
            )
            return connection.execute(
                text("SELECT role FROM users WHERE id = :user_id"),
                {"user_id": user_id},
            ).scalar_one_or_none()
    finally:
        engine.dispose()
