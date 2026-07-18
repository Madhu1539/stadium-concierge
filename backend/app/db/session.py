import logging
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine, AsyncSession
from app.config import settings

logger = logging.getLogger(__name__)

def create_db_engine(url: str):
    if url.startswith("sqlite"):
        # SQLite doesn't support pool_size / max_overflow; add timeout to prevent database locks
        return create_async_engine(
            url,
            echo=(settings.log_level == "DEBUG"),
            connect_args={"timeout": 30},
        )
    else:
        return create_async_engine(
            url,
            echo=(settings.log_level == "DEBUG"),
            pool_size=10,
            max_overflow=20,
        )

engine = create_db_engine(settings.database_url)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

async def switch_to_sqlite():
    """Switches the global database engine and session factory to a local SQLite database."""
    global engine, async_session_factory
    sqlite_url = "sqlite+aiosqlite:///./stadium.db"
    logger.warning(f"⚠️ Connection to database failed. Falling back to local SQLite: {sqlite_url}")
    settings.database_url = sqlite_url
    engine = create_db_engine(sqlite_url)
    async_session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

async def get_db():
    """FastAPI dependency — yields an async DB session per request."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

