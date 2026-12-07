"""
Database engine and session management for AgroTech / Raithanna.
Supports PostgreSQL via DATABASE_URL in production and automatically
falls back to local SQLite on D:\\Agrotech\\backend\\data\\raithanna.db
when PostgreSQL is unavailable.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

logger = logging.getLogger(__name__)

_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
_DATA_DIR.mkdir(parents=True, exist_ok=True)
SQLITE_PATH = _DATA_DIR / "raithanna.db"
SQLITE_URL = f"sqlite:///{SQLITE_PATH.as_posix()}"


class Base(DeclarativeBase):
    pass


def _resolve_database_url() -> str:
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url and env_url.startswith("postgresql"):
        try:
            test_engine = create_engine(env_url, pool_pre_ping=True, connect_args={"connect_timeout": 2})
            with test_engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            test_engine.dispose()
            logger.info("Connected to PostgreSQL database.")
            return env_url
        except Exception as exc:
            logger.warning("PostgreSQL unavailable (%s); falling back to SQLite at %s", exc, SQLITE_PATH)
    elif env_url:
        return env_url
    return SQLITE_URL


ACTIVE_DATABASE_URL = _resolve_database_url()
_IS_SQLITE = ACTIVE_DATABASE_URL.startswith("sqlite")

engine = create_engine(
    ACTIVE_DATABASE_URL,
    connect_args={"check_same_thread": False} if _IS_SQLITE else {},
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    """Create all database tables if they do not exist."""
    from backend.app.db import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized (%s)", "SQLite" if _IS_SQLITE else "PostgreSQL")


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
