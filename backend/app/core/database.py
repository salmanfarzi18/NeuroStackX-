from pathlib import Path

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings


def connect_mysql():
    url = URL.create(
        "mysql+pymysql", username=settings.DB_USER, password=settings.DB_PASSWORD,
        host=settings.DB_HOST, port=settings.DB_PORT, database=settings.DB_NAME,
    )
    connection_engine = create_engine(
        url, pool_pre_ping=True, pool_recycle=3600,
        connect_args={"connect_timeout": 3},
        hide_parameters=True,
    )
    try:
        with connection_engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except OperationalError:
        connection_engine.dispose()
        raise
    return connection_engine


def connect_database():
    if settings.DATABASE_URL:
        url = make_url(settings.DATABASE_URL)
        if url.get_backend_name() not in {"postgres", "postgresql"}:
            raise ValueError("DATABASE_URL must use PostgreSQL.")
        postgres = create_engine(
            url.set(drivername="postgresql+psycopg"), pool_pre_ping=True,
            pool_size=5, max_overflow=3, connect_args={"connect_timeout": 5},
            hide_parameters=True,
        )
        return postgres, False
    if settings.is_production or settings.DATABASE_MODE == "mysql":
        return connect_mysql(), False

    if settings.DATABASE_MODE == "auto" and settings.DB_PASSWORD:
        try:
            return connect_mysql(), False
        except OperationalError:
            pass

    backend = Path(__file__).resolve().parents[2]
    path = settings.SQLITE_PATH or backend / "warehouse.db"
    legacy_path = backend.parent / "warehouse.db"
    if settings.SQLITE_PATH is None and not path.exists() and legacy_path.exists():
        path = legacy_path
    connection_engine = create_engine(
        URL.create("sqlite", database=path.resolve().as_posix()),
        connect_args={"check_same_thread": False},
        hide_parameters=True,
    )

    @event.listens_for(connection_engine, "connect")
    def set_sqlite_pragma(dbapi_connection, _):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()

    return connection_engine, True


engine, is_sqlite = connect_database()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
