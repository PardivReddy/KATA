import os

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, make_url


def normalize_database_url(database_url: str | URL) -> URL:
    """Use psycopg 3 when a provider supplies the generic PostgreSQL scheme."""
    url = make_url(database_url)
    if url.drivername == "postgresql":
        return url.set(drivername="postgresql+psycopg")
    return url


def create_database_engine():
    """Create an engine from the configured PostgreSQL URL."""
    return create_engine(normalize_database_url(os.environ["DATABASE_URL"]))
