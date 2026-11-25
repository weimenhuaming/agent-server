# app/db/base.py
from typing import Any, AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

class Base(DeclarativeBase):
    pass

# 数据库引擎
engine = create_async_engine(
    settings.database_url,
    pool_pre_ping=True,     # 拿连接前ping一下，剔除死连接（大厂必开！）
    pool_size=10,           # 常驻连接数
    max_overflow=20,        # 临时溢出上限
    pool_recycle=300,       # 5分钟回收，防止mysql断开空闲连接
    echo=False,             # 生产关闭SQL日志，开发可以开True
)

# 2. session工厂
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,  # 提交后对象不失效，service层常用
    autoflush=False
)

# 3. 依赖注入：每个请求一个session（FastAPI标准）
async def get_db() -> AsyncGenerator[AsyncSession, Any]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            raise
        finally:
            await session.close()