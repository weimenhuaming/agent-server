"""
把 MySQL 里 pending 的知识块向量化写入 Milvus（幂等可重跑）。

运行：uv run python -m scripts.script_embedding_kb --collection knowledge
"""

import argparse
import asyncio

from services.agent_service.rag.dualwrite import vectorize_pending
from app.infras.db.mysql_client import AsyncSessionLocal
from app.infras.vector import milvus_client
from app.infras.vector.vrepo_collection import CollectionRepo
from app.infras.vector.vrepo_document import DocumentRepo


async def main(collection: str) -> None:
    client = milvus_client.get_client()
    CollectionRepo(client).create(collection)

    async with AsyncSessionLocal() as db:
        n = await vectorize_pending(db, client, collection)

    print(f"本次向量化 {n} 块，Milvus 集合 {collection} 现有 {DocumentRepo(client).count(collection)} 条")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--collection", default="knowledge", help="目标集合名")
    args = parser.parse_args()
    asyncio.run(main(args.collection))