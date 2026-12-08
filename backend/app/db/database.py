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
    """Create all database tables and apply non-destructive column migrations if needed."""
    from sqlalchemy import inspect, text
    from backend.app.db import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    try:
        insp = inspect(engine)
        if insp.has_table("admin_usage_wallets"):
            existing = {col["name"] for col in insp.get_columns("admin_usage_wallets")}
            migrations = {
                "phone_ai_active": "BOOLEAN DEFAULT 0",
                "default_state": "VARCHAR(80) DEFAULT 'Karnataka'",
                "default_district": "VARCHAR(80) DEFAULT 'Haveri'",
                "default_lang": "VARCHAR(16) DEFAULT 'kn'",
            }
            with engine.begin() as conn:
                for col_name, col_def in migrations.items():
                    if col_name not in existing:
                        conn.execute(text(f"ALTER TABLE admin_usage_wallets ADD COLUMN {col_name} {col_def}"))
    except Exception as exc:
        logger.warning("Non-destructive schema migration notice: %s", exc)
    logger.info("Database initialized (%s)", "SQLite" if _IS_SQLITE else "PostgreSQL")


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
