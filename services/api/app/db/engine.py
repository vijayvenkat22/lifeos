from sqlalchemy import URL, Engine, create_engine

from app.core.config import Settings


def build_engine(settings: Settings) -> Engine:
    if settings.db_password is None:
        raise ValueError("Database password is required")

    password = settings.db_password.get_secret_value()
    if not password:
        raise ValueError("Database password must not be empty")

    url = URL.create(
        drivername="postgresql+psycopg",
        username=settings.db_user,
        password=password,
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
    )

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=0,
        pool_timeout=5,
        connect_args={
            "connect_timeout": 5,
            "options": "-c statement_timeout=5000",
        },
    )
