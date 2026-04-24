"""Async SQLAlchemy engine and session factory for SQLite.

Configures WAL mode and busy_timeout for concurrent read/write access.
Provides the ``get_db`` dependency for FastAPI route injection.
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy import event

from app.core.config import settings

# Create async engine with SQLite-specific connect args.
# check_same_thread=False allows usage across async task switches.
async_engine = create_async_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},
)

# Enable WAL mode and busy_timeout on every connection.
# WAL mode allows concurrent readers while a writer holds the lock.
# busy_timeout=5000 makes SQLite wait up to 5s for a locked database.
@event.listens_for(async_engine.sync_engine, "connect")
def _set_sqlite_pragmas(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


# Session factory bound to the async engine.
# expire_on_commit=False keeps attribute values accessible after commit.
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db():
    """FastAPI dependency that yields an async database session.

    Commits on success, rolls back on exception.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
