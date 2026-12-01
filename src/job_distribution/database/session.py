from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from job_distribution.core.config import settings

engine = create_async_engine(
    settings.database_url,
    poolclass=NullPool   # Prevents sqlalchemy from reusing connections between sessions.
)

db = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)
