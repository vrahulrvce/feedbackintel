from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import StaticPool

from config import settings

_sqlite = settings.database_url.startswith("sqlite")
_engine_kwargs: dict = (
    {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool}
    if _sqlite
    else {"pool_pre_ping": True}
)
engine = create_async_engine(settings.database_url, echo=False, **_engine_kwargs)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    from models import feedback_item, insight_query, eval_result  # noqa: F401
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
