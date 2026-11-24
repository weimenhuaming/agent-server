# app/db/base.py
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

class Base(DeclarativeBase):
    pass

# 拿到一个数据库引擎
engine = create_async_engine(settings.database_url, pool_pre_ping=True)

# 连接工厂，每次async_session()就可以执行一次数据库请求/事务
async_session: async_sessionmaker[AsyncSession] = async_sessionmaker(
    engine, expire_on_commit=False
)