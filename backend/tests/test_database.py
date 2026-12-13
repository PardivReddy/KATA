from app.database import normalize_database_url


def test_standard_postgres_url_uses_psycopg_driver():
    url = normalize_database_url(
        "postgresql://ticket:secret@db.example.com:5432/ticket_booking"
    )

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "db.example.com"
    assert url.database == "ticket_booking"


def test_explicit_psycopg_driver_is_preserved():
    url = normalize_database_url(
        "postgresql+psycopg://ticket:secret@localhost:5432/ticket_booking"
    )

    assert url.drivername == "postgresql+psycopg"
