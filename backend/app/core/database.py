"""Database connection and session management."""
import json
from contextlib import asynccontextmanager
from datetime import date, datetime
from typing import AsyncGenerator
from uuid import UUID

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.core.config import get_settings


settings = get_settings()


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    # Fetch server defaults (e.g. updated_at ON UPDATE values) eagerly so ORM
    # objects never carry expired attributes that would trigger lazy IO when
    # serialized by Pydantic after flush().
    __mapper_args__ = {"eager_defaults": True}


def _json_default(value):
    """Serialize UUID/datetime values stored in JSON columns (SQLite test mode)."""
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _engine_kwargs() -> dict:
    """Build engine kwargs that work for both PostgreSQL and SQLite (tests)."""
    url = settings.DATABASE_URL
    if url.startswith("sqlite"):
        return {
            "echo": settings.DEBUG,
            "json_serializer": lambda obj: json.dumps(obj, default=_json_default),
            "connect_args": {"check_same_thread": False},
            # NullPool keeps SQLite test connections independent of event loops
            "poolclass": NullPool,
        }
    return {
        "echo": settings.DEBUG,
        "json_serializer": lambda obj: json.dumps(obj, default=_json_default),
        "pool_size": settings.DATABASE_POOL_SIZE,
        "max_overflow": settings.DATABASE_MAX_OVERFLOW,
        "pool_timeout": settings.DATABASE_POOL_TIMEOUT,
        "pool_pre_ping": True,
        # Use NullPool for serverless environments
        "poolclass": NullPool if settings.ENVIRONMENT == "production" else None,
    }


# Create async engine
engine: AsyncEngine = create_async_engine(settings.DATABASE_URL, **_engine_kwargs())

if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine.sync_engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):  # pragma: no cover
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

# Create async session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting database session."""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    """Context manager for getting database session outside of FastAPI."""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """Initialize database connection and create tables."""
    # Import all models to register them
    from app.models import (  # noqa: F401
        user,
        plan,
        subscription,
        store,
        category,
        product,
        order,
        payment,
        coupon,
        analytics,
        audit,
        settings as platform_settings,
    )
    
    # Create tables (in production, use Alembic migrations)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    """Close database connections."""
    await engine.dispose()


# Health check
async def check_db_connection() -> bool:
    """Check if database is accessible."""
    try:
        from sqlalchemy import text
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False