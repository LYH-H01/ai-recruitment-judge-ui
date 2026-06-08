from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.core.config import settings

# Determine async DB URL based on scheme
raw_url = settings.database_url

if raw_url.startswith("sqlite"):
    # SQLite: use aiosqlite
    async_db_url = raw_url.replace("sqlite://", "sqlite+aiosqlite://")
    connect_args = {"check_same_thread": False}
else:
    # PostgreSQL: convert to asyncpg
    async_db_url = raw_url.replace("postgresql+psycopg://", "postgresql+asyncpg://")
    async_db_url = async_db_url.replace("postgresql://", "postgresql+asyncpg://")
    connect_args = {}
engine_kwargs = {"pool_pre_ping": True}

if not raw_url.startswith("sqlite"):
    engine_kwargs["pool_size"] = 10
    engine_kwargs["max_overflow"] = 20

if connect_args:
    engine_kwargs["connect_args"] = connect_args

async_engine = create_async_engine(async_db_url, **engine_kwargs)
AsyncSessionLocal = async_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
