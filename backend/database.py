"""
IoTGuard Backend — database.py
================================
SQLAlchemy async engine setup, session factory, and the shared declarative Base.

All ORM models in models.py import `Base` from here — this guarantees a single
MetaData registry, which `init_db()` uses to create tables in one shot.

Session lifecycle:
  - `get_session()` is a FastAPI dependency that yields one AsyncSession per
    HTTP request and commits / rolls back automatically.
  - The `expire_on_commit=False` flag prevents SQLAlchemy from expiring ORM
    instances after commit, which would require a second DB round-trip to
    re-load attributes in async code (a common async gotcha).
"""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from core.config import settings

logger = logging.getLogger("iotguard.database")


# ── Declarative Base ──────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    """
    Shared base class for all SQLAlchemy ORM models.
    Import this in models.py — do NOT create a second Base elsewhere.
    """
    pass


# ── Async Engine ──────────────────────────────────────────────────────────────
engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,          # Log all SQL statements in debug mode
    connect_args={"check_same_thread": False},  # Required for SQLite
)

# ── Session Factory ───────────────────────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,   # Don't expire attrs after commit in async context
    autoflush=False,          # Explicit flush gives better control in routes
    autocommit=False,
)


# ── FastAPI Dependency ────────────────────────────────────────────────────────
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency — yields a DB session and ensures it is closed after
    the request, rolling back on any unhandled exception.

    Usage in a route:
        @app.get("/example")
        async def example(db: AsyncSession = Depends(get_session)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Table Initialisation ──────────────────────────────────────────────────────
async def init_db() -> None:
    """
    Creates all tables defined on Base.metadata if they do not already exist.
    Called once from the FastAPI lifespan context manager in main.py.
    """
    # Import models here to ensure they are registered on Base.metadata
    # before create_all is called.  The noqa suppresses "imported but unused".
    import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("🗄️  Database tables verified / created.")
