from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker
)
from sqlalchemy.orm import declarative_base
from contextlib import asynccontextmanager

from app.config import settings

Base = declarative_base()

engine = None
AsyncSessionLocal = None


async def init_db():
    global engine, AsyncSessionLocal
    
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=False,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_pre_ping=True,
    )
    
    AsyncSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )
    
    async with engine.begin() as conn:
        from app.models.chat import Chat, ChatUser
        from app.models.message import Message
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    global engine
    
    if engine:
        await engine.dispose()


@asynccontextmanager
async def get_async_session():
    if AsyncSessionLocal is None:
        raise RuntimeError("Database not initialized.")
    
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_session():
    async with get_async_session() as session:
        yield session


async def check_db_connection():
    try:
        async with get_async_session() as session:
            await session.execute("SELECT 1")
            return True
    except Exception as e:
        return False