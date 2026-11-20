from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

engine = None
is_sqlite = False

try:
    # Construct base connection without database name to ensure the schema can be created
    base_url = f"mysql+pymysql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}"
    temp_engine = create_engine(base_url, connect_args={"connect_timeout": 3})
    with temp_engine.connect() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {settings.DB_NAME}"))
        conn.commit()
    temp_engine.dispose()

    # Core SQLAlchemy connection
    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=3600
    )
    # Test active connection
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    print("\n>>> Database status: CONNECTED TO MYSQL SERVER.\n")
except Exception as e:
    # MySQL connection failed or not configured, gracefully fallback
    print("\n>>> Database routing: Launching local SQLite database (warehouse.db) for testing.\n")
    is_sqlite = True
    import os
    backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    db_path = os.path.join(backend_dir, "warehouse.db")
    if not os.path.exists(db_path):
        root_db = os.path.join(os.path.dirname(backend_dir), "warehouse.db")
        if os.path.exists(root_db):
            db_path = root_db
    sqlite_url = f"sqlite:///{db_path.replace(os.sep, '/')}"
    engine = create_engine(
        sqlite_url,
        connect_args={"check_same_thread": False} if "sqlite" in sqlite_url else {}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
