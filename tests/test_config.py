from app.core.config import Settings, is_local_database_url


def test_local_database_detection():
    assert is_local_database_url("postgresql+asyncpg://u:p@localhost:5432/db")
    assert is_local_database_url("postgresql://u:p@127.0.0.1:5432/db")
    assert is_local_database_url("postgresql://u:p@[::1]:5432/db")
    assert not is_local_database_url("postgresql://u:p@db.example.com:5432/db")


def test_local_database_urls_do_not_force_tls():
    settings = Settings(DATABASE_URL="postgresql+asyncpg://u:p@localhost:5432/db")

    assert settings.PG_SYNC_URL == "postgresql+psycopg://u:p@localhost:5432/db"
    assert "sslmode" not in settings.PG_CONNINFO
    assert "statement_timeout" in settings.PG_CONNINFO


def test_hosted_database_urls_add_tls_without_duplicates():
    settings = Settings(
        DATABASE_URL=(
            "postgresql+asyncpg://u:p@db.example.com:5432/postgres"
            "?sslmode=verify-full"
        )
    )

    assert settings.PG_SYNC_URL.count("sslmode=") == 1
    assert "sslmode=verify-full" in settings.PG_SYNC_URL
    assert settings.PG_CONNINFO.count("sslmode=") == 1
    assert "options=-c%20statement_timeout%3D180000" in settings.PG_CONNINFO
