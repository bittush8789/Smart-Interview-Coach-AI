"""
Database engine, session management, and base model.
Uses modern SQLAlchemy 2.0 patterns.
"""

import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session
from .config import settings
import structlog

logger = structlog.get_logger(__name__)


class Base(DeclarativeBase):
    """Modern SQLAlchemy 2.0 declarative base."""
    pass


def _get_engine():
    """Create the database engine with appropriate config per dialect."""
    connect_args = {}
    if settings.DATABASE_URL.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        # Ensure data directory exists for SQLite
        db_path = settings.DATABASE_URL.replace("sqlite:///", "")
        if db_path.startswith("./"):
            db_path = db_path[2:]
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

    engine = create_engine(
        settings.DATABASE_URL,
        connect_args=connect_args,
        pool_pre_ping=True,  # Verify connections before use
        echo=settings.DEBUG,
    )

    # Enable WAL mode for SQLite (better concurrent read performance)
    if settings.DATABASE_URL.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = _get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Create all tables. Called once on startup."""
    Base.metadata.create_all(bind=engine)
    logger.info("database_initialized", url=settings.DATABASE_URL)


def get_db():
    """
    FastAPI dependency that provides a database session per request.
    Automatically commits on success, rolls back on error.
    """
    db: Session = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
