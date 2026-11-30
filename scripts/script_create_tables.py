"""
按 ORM 模型创建 MySQL 表（已存在的表会跳过，不会删除数据）。

运行：uv run python -m scripts.script_create_tables
"""

import asyncio

from app.infras.db.models import Base
from app.infras.db.mysql_client import engine


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("表已就绪：" + "、".join(t.name for t in Base.metadata.sorted_tables))


if __name__ == "__main__":
    asyncio.run(main())