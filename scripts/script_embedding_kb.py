"""
把 MySQL 里 pending 的知识块向量化写入 Milvus（幂等可重跑）。

运行：uv run python -m scripts.script_embedding_kb
"""

import asyncio

from app.core.rag.dualwrite import vectorize_pending
from app.infras.db.mysql_client import AsyncSessionLocal
from app.infras.vector import milvus_client
from app.infras.vector.vrepo_collection import CollectionRepo
from app.infras.vector.vrepo_document import DocumentRepo


async def main() -> None:
    client = milvus_client.get_client()
    CollectionRepo(client).create()

    async with AsyncSessionLocal() as db:
        n = await vectorize_pending(db, client)

    print(f"本次向量化 {n} 块，Milvus 现有 {DocumentRepo(client).count()} 条")


if __name__ == "__main__":
    asyncio.run(main())